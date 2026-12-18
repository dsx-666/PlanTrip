"""Offline review probes. These confirm current behavior, not desired behavior.

Only selected source definitions are executed. No application imports, external
requests, database connections, model calls, or existing-data writes are made.
"""

import ast
import asyncio
import contextlib
import copy
import io
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from pydantic import BaseModel, Field, RootModel
from sklearn.cluster import KMeans
from typing import Any, Literal, Union


ROOT = Path(__file__).resolve().parents[1]
RESULTS = []


def definitions(relative_path, names, environment=None):
    path = ROOT / relative_path
    source = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
    nodes = [copy.deepcopy(node) for node in source.body
             if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
             and node.name in names]
    for node in nodes:
        node.decorator_list = []
    module = ast.Module(
        body=[ast.ImportFrom(module="__future__",
                             names=[ast.alias(name="annotations")], level=0), *nodes],
        type_ignores=[],
    )
    env = dict(environment or {})
    exec(compile(ast.fix_missing_locations(module), str(path), "exec"), env)
    return env


def record(name, observation):
    RESULTS.append({"check": name, "observed": observation})


class FakeChain:
    def __or__(self, other):
        return self

    async def ainvoke(self, inputs):
        return SimpleNamespace(content="offline summary", info=["only one suggestion"])


class FakeSocket:
    def __init__(self):
        self.sent = []

    async def send_message(self, message):
        self.sent.append(message)

    async def recv(self):
        return "pong"


async def run():
    paths = sorted((ROOT / "src").rglob("*.py")) + [ROOT / "__main__.py"]
    errors = []
    for path in paths:
        try:
            ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        except SyntaxError as error:
            errors.append({"file": str(path.relative_to(ROOT)), "line": error.lineno})
    record("syntax_only", {"files": len(paths), "errors": errors})

    env = definitions("src/graph/function/UseFunction.py",
                      {"summary_trip_attraction", "summary_attraction"},
                      {"trip_summary_prompt": FakeChain(),
                       "trip_summary_attraction_prompt": FakeChain(),
                       "AttractionInfo": object})
    socket = FakeSocket()
    state = SimpleNamespace(
        user_info=[], tool_info=[], info_summary="", input_config={"rag_context": "", "user": ""},
        filtered_attractions=[
            {"name": "A", "location": "111,30", "day": 0, "suggestion": "a"},
            {"name": "B", "location": "112,31", "day": 1, "suggestion": "b"},
        ], day=2, date="2026-10-01", ws_client=socket,
    )
    await env["summary_trip_attraction"](state, object())
    dates = [day["date"] for day in socket.sent[-1]["context"]]
    assert dates == ["2026-10-01", "2026-10-01"]
    record("multiday_dates", dates)

    state.day = 3
    try:
        await env["summary_trip_attraction"](state, object())
    except KeyError as error:
        record("missing_day_group", type(error).__name__)
    else:
        raise AssertionError("Expected missing-day lookup failure")

    try:
        await env["summary_attraction"](
            state, SimpleNamespace(with_structured_output=lambda schema: object()))
    except IndexError as error:
        record("short_suggestion_output", type(error).__name__)
    else:
        raise AssertionError("Expected suggestion-length failure")

    structs = definitions("src/graph/classes/Struct.py", {"ChoicePlan"},
                          {"BaseModel": BaseModel, "Field": Field,
                           "RootModel": RootModel, "Literal": Literal,
                           "Union": Union, "Any": Any})
    invalid = structs["ChoicePlan"](name=["A", "B"], location=[[999, 999]],
                                    suggestion=[], date="not-a-date", day=-2)
    record("business_invalid_choice_accepted", invalid.model_dump())

    ws_env = definitions("src/server/Websocket.py", {"MyWebsocket"},
                         {"asyncio": asyncio, "json": json})
    client = ws_env["MyWebsocket"]("ws://unused.invalid")
    client.websocket = FakeSocket()
    response = await client.wait_response()
    assert response == "pong"
    dispatch = definitions("src/server/UseWebsocket.py", {"use_agent"})
    try:
        await dispatch["use_agent"](response, client)
    except TypeError as error:
        record("heartbeat_reaches_business_dispatch", type(error).__name__)
    else:
        raise AssertionError("Expected unfiltered heartbeat failure")

    choice = definitions("src/graph/function/CreateNode.py", {"create_change_choice_node"})
    change_state = SimpleNamespace(
        step=1, intermediate_steps=[], attractions=[], is_log=False,
        plan=SimpleNamespace(day=1, date="2026-10-01", name=["A"],
                             location=[[30, 111]], suggestion=["a"]),
    )
    node = choice["create_change_choice_node"](None)
    await node(change_state)
    await node(change_state)
    assert len(change_state.attractions) == 2
    record("duplicate_choice_has_no_code_guard", len(change_state.attractions))

    geo = definitions("src/model/Clustering.py",
                      {"haversine", "manual_spectral_clustering_geo"},
                      {"np": np, "KMeans": KMeans})
    raw = geo["haversine"](30, 110, 30, 111)
    corrected = geo["haversine"](*np.radians([30, 110, 30, 111]))
    record("nearby_distance_degree_vs_radian", {
        "raw_degrees_km": round(float(raw), 3),
        "converted_radians_km": round(float(corrected), 3),
        "note": "Clustering converts radians correctly; nearby_friends does not.",
    })
    try:
        geo["manual_spectral_clustering_geo"]([[30, 111], [31, 112]], n_clusters=3)
    except ValueError as error:
        record("fewer_pois_than_days", str(error))
    else:
        raise AssertionError("Expected sample-count failure")

    calls = []
    def fake_get(*args, **kwargs):
        calls.append(kwargs)
        return SimpleNamespace(json=lambda: {"pois": [
            {"typeCode": "180400", "name": f"POI {i}", "lonlat": "111,30"}
            for i in range(10)
        ]})

    nearby = definitions("src/middleware/TripTools.py", {"search_attraction_by_location"},
                         {"requests": SimpleNamespace(get=fake_get),
                          "json": json, "sleep": lambda seconds: None})
    points = nearby["search_attraction_by_location"](5, "1500", "111,30")
    assert len(points) == 10
    record("nearby_num_is_not_a_result_cap", {"requested": 5, "returned": len(points),
                                               "explicit_timeout": "timeout" in calls[0]})

    agent_env = definitions("src/classes/ModelClass.py", {"BaseLLM", "Agent"},
                            {"override": lambda method: method,
                             "create_openai_tools_agent": lambda **kwargs: kwargs})
    agent = agent_env["Agent"]("old-model", [], None)
    change_result = agent.change_llm_config("new-model")
    assert agent.get_llm() == "old-model"
    record("model_switch_keeps_old_get_llm", {"reported_success": change_result["bool"],
                                               "get_llm": agent.get_llm(),
                                               "agent_model": agent.get_model()["llm"]})

    events = []
    class FakeFaiss:
        @staticmethod
        def load_local(*args, **kwargs):
            raise PermissionError("offline simulated temporary read error")

        @staticmethod
        def from_documents(documents, embeddings):
            events.append({"replacement_document_count": len(documents)})
            return SimpleNamespace(save_local=lambda path: events.append({"save_to": path}))

    rag = definitions("src/rag/RAG.py", {"update_load_rag"},
                      {"Document": lambda **kwargs: kwargs, "FAISS": FakeFaiss})
    rag["update_load_rag"]("new document", [1, 2], object(), "city")
    record("rag_read_error_attempts_index_replacement", events)


if __name__ == "__main__":
    with contextlib.redirect_stdout(io.StringIO()):
        asyncio.run(run())
    print(json.dumps(RESULTS, ensure_ascii=True, indent=2))
