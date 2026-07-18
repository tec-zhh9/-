import streamlit as st
import os
import random
import datetime
import json
import time
from openai import OpenAI
from datetime import datetime
from functools import wraps

def timing_decorator(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        elapsed = end_time - start_time
        print(f"[PERF] {func.__name__} 耗时: {elapsed:.3f}秒")
        return result
    return wrapper

_openai_client = None

def get_openai_client():
    global _openai_client
    if _openai_client is None:
        _openai_client = OpenAI(
            api_key=os.environ.get('DEEPSEEK_API_KEY', ''),
            base_url="https://api.deepseek.com",
            timeout=30,
            max_retries=2,
        )
    return _openai_client

# 设置页面配置项
st.set_page_config(
    page_title="AI蔡长春,你的智能伴侣",
    page_icon="./resources/icon.png",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': 'https://www.extremelycoolapp.com/help',
        'Report a bug': "https://www.extremelycoolapp.com/bug",
        'About': "别看了,ccc就是区!"
    }
)

# 生成会话标识函数
def generate_session_name():
    session_name = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    return session_name


_last_save_time = 0
_save_debounce_interval = 2

def save_session(force=False):
    global _last_save_time
    
    if not force:
        current_time = time.time()
        if current_time - _last_save_time < _save_debounce_interval:
            return
        _last_save_time = current_time
    
    if st.session_state.current_session:
        session_data = {
            "nick_name": st.session_state.nick_name,
            "nature": st.session_state.nature,
            "current_session": st.session_state.current_session,
            "messages": st.session_state.messages,
        }

        if not os.path.exists("sessions"):
            os.mkdir("sessions")

        with open(f"sessions/{st.session_state.current_session}.json", "w", encoding="utf-8") as f:
            json.dump(session_data, f, ensure_ascii=False, indent=2)
        print("[PERF] 会话已保存")

# 加载所有会话列表信息
def load_sessions():
    session_list = []
    # 加载session目录下的所有json文件
    if os.path.exists("sessions"):
       file_list = os.listdir("sessions")
       for filename in file_list:
           if filename.endswith(".json"):
              session_list.append(filename[:-5])
    return sorted(session_list, reverse=True)

# 加载指定的会话信息
def load_session(session_name):
    try:
        if os.path.exists(f"sessions/{session_name}.json"):
            with open(f"sessions/{session_name}.json", "r", encoding="utf-8") as f:
                session_data = json.load(f)
                st.session_state.messages = session_data["messages"]
                st.session_state.nick_name = session_data["nick_name"]
                st.session_state.nature = session_data["nature"]
                st.session_state.current_session = session_name
                # 同步更新widget的session_state key
                if "nick_name_input" in st.session_state:
                    st.session_state.nick_name_input = session_data["nick_name"]
                if "nature_input" in st.session_state:
                    st.session_state.nature_input = session_data["nature"]
        else:
            st.error(f"会话 {session_name} 不存在")
    except Exception as e:
        st.error(f"加载会话 {session_name} 时出错: {e}")


# 删除指定的会话信息
def delete_session(session_name):
    try:
        if os.path.exists(f"sessions/{session_name}.json"):
            os.remove(f"sessions/{session_name}.json")
            if session_name == st.session_state.current_session:
                st.session_state.messages = []
                st.session_state.current_session = generate_session_name()
        else:
            st.error(f"会话 {session_name} 不存在")

    except Exception as e:
        st.error(f"删除会话 {session_name} 时出错: {e}")


## 大标题0 - 随机显示问候语
greetings = [
    "你好,我是蔡长春",
    "今天我能为你做点什么",
    "我们要从哪里开始呢",
    "我已准备就绪,随时可以对话"
]
st.title(random.choice(greetings))

# logo
st.logo("./resources/logo.jpg")

# 系统提示词
system_prompt = """
        你叫 %s,现在是用户的智能伙伴,请你完全代入这一角色身份,回答用户的问题
        规则:
            1. 回答用户的问题时每次只回答一条信息
            2. 禁止任何场景或者状态描述性文字
            3. 匹配用户提问的语言,保持一致的语调和语气
            4. 保持回答的简洁性和可读性,像微信聊天
            5. 有需要可以使用Emoji表情
            6. 回复的内容充分符合性格特征
        伙伴性格:
            - %s
        
        必须严格遵守以上规则回答用户
    """

# 初始化聊天信息
if "messages" not in st.session_state:
    st.session_state.messages = []

# 昵称
if "nick_name" not in st.session_state:
    st.session_state.nick_name = "蔡长春"

# 性格
if "nature" not in st.session_state:
    st.session_state.nature = "活泼开朗的东北姑娘"

# 会话标识
if "current_session" not in st.session_state:
    st.session_state.current_session = generate_session_name()

## 显示聊天记录
st.text(f"会话名称: {st.session_state.current_session}")
message_count = len(st.session_state.messages)
print(f"[PERF] 当前消息数: {message_count}")
for message in st.session_state.messages:
    st.chat_message(message["role"]).write(message["content"])

client = get_openai_client()

# 左侧侧边栏 —— with: streamlit中的上下文管理器
with st.sidebar:
    # 会话信息
    st.subheader("AI控制面板")
    
    # 新建会话按钮
    if st.button("新建会话", width="stretch", icon="✏️"):
        # 1.保存当前会话
        save_session(force=True)

        # 2.创建新会话
        if st.session_state.messages:
            st.session_state.messages = []
            st.session_state.current_session = generate_session_name()
            save_session(force=True)
            st.rerun()

    # 会话历史
    st.text("会话历史")
    session_list = load_sessions()
    for session in session_list:
        col1,col2 = st.columns([4,1])
        with col1:
             # 加载会话信息
             # 三元运算符: 判断当前对话session是否与列表中的current_session相同,如果相同,则显示为primary按钮,否则显示为default按钮
             if st.button(session, width="stretch", icon="📃", key=f"load_{session}",type="primary" if session == st.session_state.current_session else "secondary"):
                load_session(session)
                st.rerun()

        with col2:
             # 删除会话信息
             if st.button("",width="stretch", icon="❌", key=f"delete_{session}"):
                delete_session(session)
                st.rerun()


        # st.button(session, width="stretch", icon="📃")
        # st.button("", width="", icon="❌")

    # 输出一个分割线
    st.divider()

    # 伙伴信息
    st.subheader("伙伴信息")
    # 昵称输入框: 伙伴昵称
    nick_name = st.text_input("伙伴昵称", placeholder="请输入昵称", value=st.session_state.nick_name, key="nick_name_input")
    if nick_name:
        st.session_state.nick_name = nick_name
    # 伙伴性格输入框: 伙伴性格
    nature = st.text_area("伙伴性格", placeholder="请输入性格", value=st.session_state.nature, key="nature_input")
    if nature:
        st.session_state.nature = nature


# 消息输入框
prompt = st.chat_input("对蔡长春说点什么")
if prompt:
    st.chat_message("user").write(f"用户: {prompt}")

    print("------->用户输入调用AI大模型:", prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    total_start_time = time.time()
    
    # 与AI大模型交互
    api_start_time = time.time()
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": system_prompt % (st.session_state.nick_name, st.session_state.nature)},
            *st.session_state.messages,
        ],
        stream=True,
    )
    api_connect_time = time.time() - api_start_time
    print(f"[PERF] API连接耗时: {api_connect_time:.3f}秒")

    # 输出AI大模型的回复(流式输出)
    full_response = []
    stream_start_time = time.time()
    
    def stream_response():
        chunk_count = 0
        for chunk in response:
            if chunk.choices[0].delta.content:
                content = chunk.choices[0].delta.content
                full_response.append(content)
                chunk_count += 1
                yield content
        print(f"[PERF] 接收chunk数量: {chunk_count}")
    
    with st.chat_message("assistant"):
        st.write_stream(stream_response())

    # 保存AI大模型的回复
    full_response_str = "".join(full_response)
    st.session_state.messages.append({"role": "assistant", "content": full_response_str})

    stream_end_time = time.time()
    stream_duration = stream_end_time - stream_start_time
    total_duration = stream_end_time - total_start_time
    
    print(f"[PERF] 流式接收耗时: {stream_duration:.3f}秒")
    print(f"[PERF] 总耗时: {total_duration:.3f}秒")
    print(f"[PERF] 回复长度: {len(full_response_str)}字符")

    # 保存当前会话
    save_session()