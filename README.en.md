[한국어](README.md) · **English**　 /　[All projects](https://github.com/KIM-WAN-TAE/KIM-WAN-TAE/blob/main/README.en.md)　 /　[CI](https://github.com/KIM-WAN-TAE/ros2-tool-assistant/actions/workflows/checks.yml)

# Korean tool assistant | ROS 2

A tool name such as “M3” must not become a length measurement. This project separates complete measurement expressions from tool requests and converts structured model output into ROS messages.

## Command handling

| Input | Expected handling |
| --- | --- |
| `10~12cm` | Publish the midpoint, 11 cm |
| `M3` | Route to language processing |
| `DELIVER` with the nickname `니뻐` | Normalize to `{"mode":"DELIVER","tool":"nipper","section":0}` |
| Delivery without a tool | Ask for clarification and withhold the command |

The [inference engine](llm_node/llm_node/llm_inference.py) looks for intent in the last clause and tool names in the whole utterance. Rules, retrieved examples and a local GGUF model resolve the request. The [shared validator](llm_node/llm_node/commands.py) checks mode, tool and section.

## Interfaces

- The [web UI](llm_node/llm_node/app_node.py) publishes to `/aiot/string/llm_cmd`, tracks active tasks and checks for outstanding tools on finish.
- The [text node](llm_node/llm_node/ros2_chat_node.py) subscribes to `/tool_chat/in` and routes to `/zeus/string/llm_cmd` or `/zeus/float/length_val`.

Build with `colcon build --packages-select llm_node` in a ROS 2 workspace, then run `source install/setup.bash`. Set `MODEL_PATH` and `MODE_RAG_JSONL`. Choose `ros2 run llm_node app_node` or `ros2 run llm_node ros2_chat_node`. Live inference requires a GGUF model, llama-cpp-python, PyTorch, LangChain, FAISS and the web dependencies. The robot controller is external. Tests cover parsing and payload validation.


## Local checks

```bash
python3 -m unittest discover -s tests -v
```
