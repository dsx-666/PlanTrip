from ..classes.State import TripPlan,TripChangeReactAgent
from ...interfaces.StateABC import IState


async def wait_input(state:TripPlan) -> str:
    if state.ws_client:
        await state.ws_client.send_message({
          "type": "chat",
          "content": state.qus
        })
        ans = await state.ws_client.wait_response()
    else:
        ans = input(state.qus)
    if isinstance(ans,dict):
        result = ans["context"]
    else:
        result = ans
    return result
async def wait_change_input(state:TripChangeReactAgent) -> str:
    if state.ws_client:
        await state.ws_client.send_message({
          "type": "chat",
          "content": state.plan.qus
        })
        ans = await state.ws_client.wait_response()
    else:
        ans = input(state.plan.qus)
    if isinstance(ans,dict):
        result = ans["context"]
    else:
        result = ans
    return result