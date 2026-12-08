S1 回答：
	1. 
		- 首先是update函数，更新上一步的状态(若有的话)
		- 然后阅读SystemPromptStep步骤，弄清自己要扮演的角色以及要做的任务
		- agent将变量以及可选工具记录，供后续大模型使用
		- 然后开始循环(在Agent允许的最大步数中)
		- 在每一步检查是否需要调用工具和LLM的token计算
		- 最后若达到想要的结果就返回最终结果，以及每次使用的工具等
	2. 返回的是一段错误的 observation
	3. 工具调用失败后，因为捕获层是"try:
                chat_message = self.model.parse_tool_calls(chat_message)
            except Exception as e:
                raise AgentParsingError(f"Error while parsing tool call from model output: {e}", self.logger)"，所以不会停止run，而是会继续执行；下一轮看到的消息原文是从"tool_call.function.arguments = parse_json_if_needed(tool_call.function.arguments)"得到.