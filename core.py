import os
import toml
import litellm
import loggingSys
import Prompts
from tavily import TavilyClient
from pydantic import BaseModel
from json import loads


#CoreProcesser
class Core:
    __searchResult = None
    __currentSearchIndex = -1
    __contexedqQuestionNow = None
    
    @staticmethod
    def NewConversation(question:str):
        
        replytext = ""
        
        Core.__currentSearchIndex = -1
        
        loggingSys.logger.info(f"获取到新的问题串...{question}")
        replytext += f"❓ {question}\n"
        
        Core.__contexedqQuestionNow = LLM.Context_NewConversation(question)
        loggingSys.logger.info(f"整理上下文得到问题...{Core.__contexedqQuestionNow}")
        replytext += f"🔍 {Core.__contexedqQuestionNow}\n"
        
        Core.__searchResult = tavilySearch.Search(Core.__contexedqQuestionNow)["results"]
        loggingSys.logger.info(f"搜索到结果x{len(Core.__searchResult)}")
        replytext += f"ℹ️ Tavily_Search...x{len(Core.__searchResult)}\n"
        
        replytext += Core.ResearchAnotherWeb(True)
        
        return replytext
    
    @staticmethod
    def NextQuestion(question:str):
        replytext = ""
        Core.__currentSearchIndex = -1
        replytext += f"❓ f{question}"
        
        Core.__contexedqQuestionNow = LLM.Context_Next(question)
        loggingSys.logger.info(f"整理上下文得到问题...{Core.__contexedqQuestionNow}")
        replytext += f"🔍 {Core.__contexedqQuestionNow}"
        
        Core.__searchResult = tavilySearch.Search(Core.__contexedqQuestionNow)["results"]
        loggingSys.logger.info(f"搜索到结果x{len(Core.__searchResult)}")
        replytext += f"ℹ️ Tavily_Search...x{len(Core.__searchResult)}\n"

        replytext += Core.ResearchAnotherWeb(True)
        
        return replytext
    
    @staticmethod
    def ResearchAnotherWeb(isNext:bool):
        
        replytext = ""
        
        if isNext is None:
            raise TypeError
        
        if isNext:
            Core.__currentSearchIndex += 1
        else:
            Core.__currentSearchIndex -= 1

        if Core.__currentSearchIndex >= len(Core.__searchResult):
            Core.__currentSearchIndex = len(Core.__searchResult) - 1
            loggingSys.logger.info("Max num of search web, do nothing.")
            replytext += f"❌ Max num of search web, do nothing.\n"
            return replytext 
        elif Core.__currentSearchIndex < 0:
            Core.__currentSearchIndex = 0
            loggingSys.logger.info("Min num of search web, do noting.")
            return
        
        adjustmentResult = LLM.ContentAdjustment_Submit(Core.__contexedqQuestionNow, Core.__searchResult[Core.__currentSearchIndex]["raw_content"])
        webURL = f"[{Core.__searchResult[Core.__currentSearchIndex]['title']}]({Core.__searchResult[Core.__currentSearchIndex]['url']})"
        if not adjustmentResult:
            loggingSys.logger.info(f"""
{webURL}
X can't answer the question

""")
            replytext += f"❌{Core.__currentSearchIndex}. {webURL}\n"
            return replytext
        
        result = LLM.内容分析(Core.__contexedqQuestionNow,Core.__searchResult[Core.__currentSearchIndex]["raw_content"])
        loggingSys.logger.info(f"""
[{Core.__searchResult[Core.__currentSearchIndex]["title"]}]({Core.__searchResult[Core.__currentSearchIndex]["url"]})

{result}

""")
        replytext += f"✅{webURL}\n\n{result}\n"
        return replytext


class LLM:
    # 模型设置
    # 加载config
    __config = toml.load("config.toml")
    os.environ['OPENAI_API_KEY'] = __config['OPENAI_API_KEY']
    os.environ['GEMINI_API_KEY'] = __config['GEMINI_API_KEY']
    __model_judgment = __config["Judgment_Model"]
    __model_ContextSummary = __config["ContextSummary_Model"]
    __model_thinking = __config["Thinking_Model"]
    loggingSys.ModuleDebugMessage("Successfully loaded the configuration file.",__qualname__)
    
    # 对话历史
    __init_history = [{"role":"system","content":Prompts.上下文总结}]
    __conversation_history = __init_history
    
    @staticmethod
    def Context_NewConversation(message: str) -> str:
        # 复原对话记录
        LLM.__conversation_history = LLM.__init_history
        
        # 上传问题
        LLM.__conversation_history.append({"role":"user","content":message})
        loggingSys.ModuleDebugMessage("Submit to the server.",LLM.__qualname__,LLM.Context_NewConversation.__name__)
        response = litellm.completion(
            model = LLM.__model_ContextSummary,
            messages = LLM.__conversation_history
        )
        loggingSys.ModuleDebugMessage("Get the result from the server.",LLM.__name__,LLM.Context_NewConversation.__name__)
        LLM.__conversation_history.append({
            "role":"assistant",
            "content":response.choices[0].message.content
        })
        return response.choices[0].message.content
    
    @staticmethod
    def Context_Next(message:str) -> str:
        LLM.__conversation_history.append({"role":"user","content":message})
        loggingSys.ModuleDebugMessage("Submit to the server.",LLM.__name__,LLM.Context_Next.__name__)
        response = litellm.completion(
            model=LLM.__model_ContextSummary,
            messages=LLM.__conversation_history
        )
        loggingSys.ModuleDebugMessage("Get the result from the server.",LLM.__name__,LLM.Context_Next.__name__)
        LLM.__conversation_history.append({
            "role":"assistant",
            "content":response.choices[0].message.content
        })
        return response.choices[0].message.content
    
    @staticmethod
    def ContentAdjustment_Submit(question:str, content:str) -> bool:
        message = f"For the question '{question}', does the following content include information that can answer this question?:{content}"
        loggingSys.ModuleDebugMessage("Submit to the server.",LLM.__name__,LLM.ContentAdjustment_Submit.__name__)
        response = litellm.completion(
            model=LLM.__model_judgment,
            messages=[{'content':message, 'role':'user'}],
            response_format=ContentAdjustmentFormat
        )
        loggingSys.ModuleDebugMessage("Get result from the server.",LLM.__name__,LLM.ContentAdjustment_Submit.__name__)
        return loads(format(response.choices[0].message.content))["content_can_solve_questoin"]
    
    @staticmethod
    def 内容分析(question:str, content:str) -> str:
        loggingSys.ModuleDebugMessage("Submit to the server.", LLM.__name__,LLM.内容分析.__name__)
        message = f"""
  "content": "{content}",
  "question": "{question}"
"""
        response = litellm.completion(
            model = LLM.__model_thinking,
            messages=[{'role':'system','content':Prompts.内容分析},{'role':'user','content':message}]
        )
        loggingSys.ModuleDebugMessage("Get result from the server.",LLM.__name__,LLM.内容分析.__name__)
        return response.choices[0].message.content


class tavilySearch:
    #__logger = loggingSys.logger
    __config = toml.load("config.toml")
    __Tavily_client = TavilyClient(__config['TAVILY_API_KEY'])
    loggingSys.ModuleDebugMessage("Successfully loaded the configuration file.",__qualname__)
    
    @staticmethod
    def Search(query:str):
        loggingSys.ModuleDebugMessage("Submit to the server.",tavilySearch.__name__,tavilySearch.Search.__name__)
        response = tavilySearch.__Tavily_client.search(
            query=query,
            search_depth="advanced",
            max_results=20,
            include_raw_content="markdown"
        )
        loggingSys.ModuleDebugMessage("Get result from the server.",tavilySearch.__name__,tavilySearch.Search.__name__)
        return response


class ContentAdjustmentFormat(BaseModel):
    content_can_solve_questoin:bool