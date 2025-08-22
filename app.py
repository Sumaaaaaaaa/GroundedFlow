import gradio as gr
import time
from core import Core

# 2. 专门用于处理第一句话的方法 (修改为 return)
def handle_first_message(message, history):
    """
    此方法仅在对话开始时被调用一次，并直接返回结果。
    """
    response = Core.NewConversation(message)
    history.append([message, response])
    return history

# 3. 用于处理后续对话的方法 (修改为 return)
def chat_with_llm(message, history):
    """
    此方法在第一句话之后处理所有常规对话，并直接返回结果。
    """
    llm_response = Core.NextQuestion(message)
    history.append([message, llm_response])
    return history

# 4. 用于执行特殊回复的独立方法 (本身就是 return，保持不变)
def special_reply_method(message, history):
    """
    这个方法提供一个特殊的、非LLM生成的回复。
    """
    response = Core.ResearchAnotherWeb(True)
    history.append([message, response])
    return history

# 5. 调度员函数 (修改为 return)
def chat_dispatcher(message, history):
    """
    这个函数检查对话历史。
    如果历史为空，调用 handle_first_message。
    否则，调用 chat_with_llm。
    """
    if not history:  # 检查 history 是否为空列表
        return handle_first_message(message, history)
    else:
        return chat_with_llm(message, history)

# --- 使用 gr.Blocks 构建界面 ---
with gr.Blocks(theme=gr.themes.Default(primary_hue="blue")) as demo:
    gr.Markdown("## Research Sys")
    
    chatbot = gr.Chatbot(label="chat")
    
    with gr.Row():
        txt = gr.Textbox(
            show_label=False,
            placeholder="",
            container=False,
            scale=10
        )
        submit_btn = gr.Button("Submit", variant="primary", scale=1, min_width=0)
    
    special_btn = gr.Button("Research Next Content")
    
    # --- 事件处理 ---
    
    def clear_textbox():
        return gr.update(value="")

    # 事件绑定保持不变，Gradio可以同时处理 yield 和 return
    submit_event = txt.submit(
        fn=chat_dispatcher,
        inputs=[txt, chatbot],
        outputs=[chatbot],
        queue=True
    ).then(
        fn=clear_textbox,
        inputs=None,
        outputs=[txt]
    )

    submit_btn.click(
        fn=chat_dispatcher,
        inputs=[txt, chatbot],
        outputs=[chatbot],
        queue=True
    ).then(
        fn=clear_textbox,
        inputs=None,
        outputs=[txt]
    )

    special_btn.click(
        fn=special_reply_method,
        inputs=[txt, chatbot],
        outputs=[chatbot],
        queue=True
    ).then(
        fn=clear_textbox,
        inputs=None,
        outputs=[txt]
    )

demo.launch()