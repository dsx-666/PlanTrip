from modelscope.preprocessors.templates.tools_prompt import tools_prompt
from openai import max_retries

from Agent_use.src.graph.classes.State import TripLLM, TripPlan
from .function.CreateWorkFlow import *
from ..graph.classes.WorkFlow import AgentWorkFlowBuild
from ..graph.classes.State import CreateState,ReactAgent
from ..middleware.TripTools import tools, change_tools
from ..model.Agent import agent,agent_class
from ..graph.classes.ToolNode import MyToolUse, PlanToolUse
import asyncio
from ..prompt.TripChatPrompt import trip_prompt,trip_plan_tack_info_prompt,trip_plan_tool_prompt

asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
# tool_use = MyToolUse(tools)
#
#
# state = CreateState()
# input_config = {
#             "input":"请帮我分析这里面有一些什么数据",
#             "userid":2,
#             "chatid":3,
#             "history": "",
#             "summary": ""
# }
# state.create_state(ReactAgent,max_rag_index=5,max_step=20,max_index=5,max_retries=1,is_log=True,input_config=input_config)
#
# work = AgentWorkFlowBuild()
# work.create_graph(ReactAgent,ReactAgentWorkFlow,agent = agent_class,tool_use = tool_use)

# 旅游对话示例
# state = CreateState()
# input_config = {
#             "input": "你好",
#             "user": "我是一个普通用户",
#             "summary": "我正在准备去法国",
#             "history": [{"role": "user", "content": "你好"},
#                         {"role": "assistant", "content": "你好，我是一个旅游助手，你可以向我提问任何关于法国的问题。"}],
#             "rag_context": "无",
#
#         }
# state.create_state(TripLLM,
#                    prompt=trip_prompt,
#                    input_config=input_config,
#                    is_log=True,
#                    userid = "1",
#                    chatid = "1",
#                    max_history = 2
#                    )
# work = AgentWorkFlowBuild()
# work.create_graph(TripLLM,TripWorkFlow,agent = agent_class)

# 旅游规划示例
# 创建一个状态
state = CreateState()
tool_use = PlanToolUse(change_tools)
input_config = {
            "reason": "目前天气有点热想去室内",
            "rag_context": "无",
            "user": "用户是一个爱冒险的一个人",
            "preferences": "无",
            "all_attraction":"{'type': 'complete', 'context': [{'day': 1, 'date': '2026-05-01', 'name': ['三峡大坝', '三峡人家景区', '百羊寨'], 'location': [[30.83724, 111.047345], [30.80056, 111.15769], [31.31345, 110.62]], 'suggestion': ['面对这样宏大的水利工程，单纯拍照打卡会错过很多内在张力。建议你重点登上观景平台，近距离感受闸体结构的磅礴气势，同时关注泄洪或通航时的动态场景，那种工程与自然交汇的震撼感非常强烈。如果条件允许，可以安排一次库区快艇巡游，迎着江风穿梭于坝区与群山之间，既能体验速度带来的刺激，又能从水面角度重新审视这座奇迹工程的全貌。', '这里的山水格局错落有致，传统村落依山傍水而建，隐藏着不少适合深度探访的幽静水道。建议你主动放弃常规的大巴路线，尝试租用小型皮划艇或参与当地的短途溯溪活动，亲自摇桨穿过狭窄的江湾，感受两岸绝壁的压迫感与清凉水汽。游览时尽量往深处走，避开人流密集的主街，去寻访那些保留着老手艺的古屋，沉浸式地触摸这片土地的历史肌理会更有趣。', '这座山峰保留了较为原始的登山路径，坡度较陡且部分路段需要手脚并用，对体能和平衡感都有一定要求。建议你提前检查好登山杖与护膝的状态，清晨出发能避开正午的暴晒，也能享受山林间最清新的空气。行进过程中不必急于登顶，适时在突出的岩台稍作停留，深呼吸感受高处的微风，俯瞰脚下层层叠叠的林海会让你瞬间忘却疲惫。切记沿既定轨迹行走，安全永远是探索的前提。']}, {'day': 2, 'date': '2026-05-01', 'name': ['百里荒', '宜昌市三峡大瀑布旅游区', '玉泉寺'], 'location': [[30.948485, 111.51296], [30.93304, 111.31388], [30.78965, 111.68116]], 'suggestion': ['这片广袤的高山草甸视野极其开阔，风势强劲且地形起伏自然，非常适合追求自由节奏的旅行者。建议避开拥挤的观光车道，选择允许通行的区域进行轻越野或山地骑行，感受车轮碾过草甸的野趣。傍晚时分气温下降较快，务必多带一件保暖层，如果天气晴朗，不妨在营地架起装备看一场星空，这种毫无遮挡的旷野体验绝对能让你感受到大自然的辽阔与自由。', '巨大的落差带来充沛的水汽与轰鸣声，周边的岩石步道湿滑且多变，正是考验身体协调性与胆量的好地方。建议你穿着速干透气材质的衣物，勇敢尝试穿越瀑布后方的天然溶洞，感受冰凉水雾扑面而来的刺激感。攀登台阶时注意重心转换，不要只盯着前方，多留意岩壁上附着的苔藓与蕨类植物，它们记录了这片山谷的湿润气候。带上防水手机袋，随时记录水流奔腾的瞬间。', '经过前几段高强度的山野跋涉，这里提供了一个难得的沉淀空间。古刹隐匿于苍松翠柏之间，环境清幽且自带一种让人快速平静下来的磁场。建议你放慢脚步，沿着青石板路缓缓前行，仔细端详殿宇的飞檐斗拱与石刻碑文，感受岁月留下的痕迹。不必拘泥于固定的参拜流程，可以在庭院角落找一处石凳坐下，闭目听听远处的钟声与鸟鸣，让紧绷的神经彻底放松下来，为接下来的旅程蓄满能量。']}, {'day': 3, 'date': '2026-05-01', 'name': ['柴埠溪大峡谷风景区北门', '宜昌市长阳清江画廊景区'], 'location': [[30.2304, 110.94607], [30.430593, 110.985614]], 'suggestion': ['作为深入峡谷的起点，这里的地形起伏较大，原始的自然风貌能带来很强的探索空间。建议你换上防滑耐磨的徒步鞋，沿着主步道慢慢向上走，沿途留意那些少有人走的岔路，往往藏着更震撼的崖壁景观。五月山间雾气较重，记得带件防风外套，同时备好充足的水和能量补给，保持体力才能从容应对接下来的崎岖路段，把每一步都当成发现新风景的过程。', '清江水域蜿蜒曲折，两岸峰林倒影如画，但它的魅力远不止于乘船观光。建议你在水上交通的基础上，挑选几处允许靠岸的小岛或半岛进行短距离徒步，踏足那些未被完全开发的亲水滩涂，近距离观察喀斯特地貌的奇特形态。春季江水丰沛，如果遇到开放的项目，可以尝试水上摩托或漂流等速动体验，让身体直接融入水流与山风的节奏中，这种与水共舞的感觉非常解压。']}], 'summary': '这次宜昌之行将为你铺展一幅山水交错、动静相宜的探索画卷。行程巧妙地将高山草甸的旷野气息、峡谷瀑布的原始张力与清江水域的灵动幽深串联起来，整体节奏注重深度介入而非表面浏览。你在不同地貌间切换时，既能体验纵身自然的酣畅，也能在古刹与村落深处找到呼吸与沉淀的空间，让每一次出发都充满发现感。\n\n五月的山野气候温和却暗藏变数，晨间水汽氤氲且日照渐强，建议采用灵活的分层穿衣法，随时应对微气候的转换。地形上多处涉及湿滑岩阶、碎石坡道与亲水滩涂，一双高抓地力的徒步鞋和轻便支撑装备是安全探索的底线。涉水与溯溪环节较多，速干面料与防水收纳能极大提升舒适度，别忘了随身携带高能量补给与充足饮水，维持体能续航。在偏离常规步道或靠近水域时，请始终将环境评估放在首位，留意植被走向与水流态势，不盲目追逐险峻，而是学会顺着自然节奏调整步伐。\n\n真正的户外乐趣往往不在于覆盖多少坐标，而在于你能否放下预设，用感官去捕捉风穿过草甸的弧度、水撞击岩壁的韵律，以及山林间细微的生命迹象。带上敬畏与好奇出发，保持身体的敏锐与心态的松弛，这片土地自会回馈给你远超预期的壮阔与宁静。祝你在宜昌的山水间，走出属于自己的自由轨迹。'}",
            "change_attraction":"{'day': 2, 'date': '2026-05-01', 'name': ['百里荒', '宜昌市三峡大瀑布旅游区', '玉泉寺'], 'location': [[30.948485, 111.51296], [30.93304, 111.31388], [30.78965, 111.68116]], 'suggestion': ['这片广袤的高山草甸视野极其开阔，风势强劲且地形起伏自然，非常适合追求自由节奏的旅行者。建议避开拥挤的观光车道，选择允许通行的区域进行轻越野或山地骑行，感受车轮碾过草甸的野趣。傍晚时分气温下降较快，务必多带一件保暖层，如果天气晴朗，不妨在营地架起装备看一场星空，这种毫无遮挡的旷野体验绝对能让你感受到大自然的辽阔与自由。', '巨大的落差带来充沛的水汽与轰鸣声，周边的岩石步道湿滑且多变，正是考验身体协调性与胆量的好地方。建议你穿着速干透气材质的衣物，勇敢尝试穿越瀑布后方的天然溶洞，感受冰凉水雾扑面而来的刺激感。攀登台阶时注意重心转换，不要只盯着前方，多留意岩壁上附着的苔藓与蕨类植物，它们记录了这片山谷的湿润气候。带上防水手机袋，随时记录水流奔腾的瞬间。', '经过前几段高强度的山野跋涉，这里提供了一个难得的沉淀空间。古刹隐匿于苍松翠柏之间，环境清幽且自带一种让人快速平静下来的磁场。建议你放慢脚步，沿着青石板路缓缓前行，仔细端详殿宇的飞檐斗拱与石刻碑文，感受岁月留下的痕迹。不必拘泥于固定的参拜流程，可以在庭院角落找一处石凳坐下，闭目听听远处的钟声与鸟鸣，让紧绷的神经彻底放松下来，为接下来的旅程蓄满能量。']}",
            "location":"[111.316006,30.722519]",
            "history":"无",

        }
state.create_state(TripChangeReactAgent,
                    input_config=input_config,
                    is_log = False,
                    max_step = 10,
                    max_retries = 10,
                   )
work = AgentWorkFlowBuild()
work.create_graph(TripChangeReactAgent,TripChangePlanWorkFlow,agent = agent_class,tool_use = tool_use)

if __name__ == "__main__":
    # 运行旅游对话示例
    asyncio.run(work(state()))







