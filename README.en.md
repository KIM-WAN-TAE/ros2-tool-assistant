[한국어](README.md) · **English**　 /　[All projects](https://github.com/KIM-WAN-TAE/KIM-WAN-TAE/blob/main/README.en.md)　 /　[CI](https://github.com/KIM-WAN-TAE/ros2-tool-assistant/actions/workflows/checks.yml)

# Korean tool assistant | ROS 2

A tool name such as “M3” must not become a length measurement. This project separates complete measurement expressions from tool requests and converts structured model output into ROS messages.

## System architecture

Two entry points share command validation. The text node has a dedicated measurement path. The web application tracks session state and uses a separate robot namespace.

[![Routing tool requests and measurements](docs/architecture/system.svg)](docs/architecture/system.svg)

<details>
<summary>View the Mermaid diagram</summary>

```mermaid
flowchart TD
A["/tool_chat/in"] --> B["ros2_chat_node"]
B --> C{"Complete measurement?"}
C -->|Yes| D["/zeus/float/length_val"]
C -->|No| E["ToolChatEngine"]
F["Web session via app_node"] --> E
E --> G["Validate mode, tool and section"]
G -->|Text request| H["/zeus/string/llm_cmd"]
G -->|Web request| I["/aiot/string/llm_cmd"]
G -->|Invalid request| J["Withhold command"]
```

</details>

### Component interfaces

| Component | Input | Output and design decision |
| --- | --- | --- |
| [Text node](llm_node/llm_node/ros2_chat_node.py) | String on `/tool_chat/in` | Only an entire length expression becomes a Float32 measurement. A tool name containing digits stays on the intent path. |
| [Validator](llm_node/llm_node/commands.py) | Parsed intent | Normalize aliases and reject out-of-range sections. A delivery needs a known tool. |
| [Web application](llm_node/llm_node/app_node.py) | Session and request | Track outstanding tools, validate the command and publish to the AIoT controller. |

### Text request lifecycle

[![Routing operator input to ROS topics](docs/architecture/runtime.svg)](docs/architecture/runtime.svg)

<details>
<summary>View the Mermaid diagram</summary>

```mermaid
sequenceDiagram
    participant U as Text input
    participant N as Chat node
    participant E as ToolChatEngine
    participant R as ROS topics
    U->>N: Incoming utterance
    alt Entire string is a measurement
        N->>R: Float32 length in cm
    else Tool or task
        N->>E: Resolve intent and tool
        E-->>N: Structured fields
        alt Payload passes validation
            N->>R: JSON command and acknowledgement
        else Missing or invalid fields
            N->>R: Clarification on /tool_chat/out only
        end
    end
```

</details>

## Validate requests without a model

The first None leaves M3 for intent processing. The last None withholds a delivery request that lacks a tool.

```bash
python3 - <<'PY'
from llm_node.llm_node.commands import command_payload, parse_length_cm
print(parse_length_cm("M3"), parse_length_cm("10~12cm"))
print(command_payload({"mode": "DELIVER", "tool_final": "니뻐"}))
print(command_payload({"mode": "DELIVER"}))
PY
```

```text
None 11.0
{'mode': 'DELIVER', 'tool': 'nipper', 'section': 0}
None
```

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
