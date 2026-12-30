[한국어](README.md) · **English**　 /　[All projects](https://github.com/KIM-WAN-TAE?tab=repositories)　 /　[CI](https://github.com/KIM-WAN-TAE/ros2-tool-assistant/actions/workflows/checks.yml)

# Korean tool assistant | ROS 2

## When to use it

Use this interface to request tools by voice or web input. It distinguishes numbers in tool names from measurements and sends a command only when the robot has enough information.

> **Example** · The 3 in “bring M3” belongs to the name. A range such as `10-12 cm` becomes 11 cm. A request to “bring it” without a tool needs clarification.

## How it works

| Source by feature | What the code does |
| --- | --- |
| [Measure](llm_node/llm_node/commands.py#L84-L96) | `parse_length_cm()` accepts a complete number or range with an optional unit. Valid measurements bypass the language model. |
| [Interpret](llm_node/llm_node/llm_inference.py#L446-L514) | Extract the action and tool, then normalize spoken aliases such as “니뻐” to `nipper`. |
| [Validate](llm_node/llm_node/commands.py#L99-L116) | `command_payload()` checks the mode and required fields. A delivery request without a tool produces no robot command. |

**My contribution** · I separated measurements from action requests and shared validation across the web and text paths. A separate controller drives the robot.

[Architecture](#system-architecture) · [Quick start](#quick-start)

## System architecture

[한국어](README.md#시스템-아키텍처) · **English**

Only a full numeric or range match is treated as a measurement. The parser keeps **M3** intact as a tool name. If a delivery request omits the tool, the text node asks for clarification before sending any command.

[![ROS 2 · Separating measurements from tool commands](docs/architecture/system.svg)](docs/architecture/system.svg)

<details>
<summary>How each step works</summary>

1. **Route the text** · Only a complete number or length range on `/tool_chat/in` becomes a centimeter value on `/zeus/float/length_val`. A name like “M3” continues to the intent parser.
2. **Resolve intent** · Extract task mode, tool and section from text or web requests and normalize tool aliases. The web interface also tracks tools on loan in the session.
3. **Validate the request** · Check the mode, tool and section range of 0–6. If a delivery has no tool, withhold the command. The text node asks for clarification on `/tool_chat/out`.
4. **Dispatch to the robot** · The text node publishes validated JSON to `/zeus/string/llm_cmd` and the web app uses `/aiot/string/llm_cmd`. The receiving controller handles tool localization and motion.

</details>

<details>
<summary>View detailed flow · Mermaid</summary>

```mermaid
flowchart TB
    A(["/tool_chat/in · Text message"])
    B(["Web session · Flask and Socket.IO"])
    C{"ros2_chat_node · Is the entire message a length?"}
    D["app_node · Track tools in the current session"]
    E(["/zeus/float/length_val · Float32 · cm"])
    F["ToolChatEngine · Identify the requested task"]
    G{"command_payload · Are the mode, tool and section valid?"}
    H(["/zeus/string/llm_cmd · JSON · text node"])
    I(["Withhold command · Invalid or missing fields"])
    J(["/aiot/string/llm_cmd · JSON · web app"])
    classDef source fill:#f3f7fb,stroke:#96b9de,color:#18324e,stroke-width:2px
    class A,B source
    classDef operation fill:#e0eaf5,stroke:#709fd2,color:#18324e,stroke-width:2px
    class D,F operation
    classDef decision fill:#bdd3ea,stroke:#3c7bbe,color:#162d46,stroke-width:2px
    class C,G,I decision
    classDef result fill:#22466d,stroke:#22466d,color:#ffffff,stroke-width:2px
    class E,H,J result
    A -->|"on_text"| C
    B -->|"request"| D
    C -->|"length"| E
    C -->|"tool request"| F
    D -->|"web request"| F
    F -->|"parsed intent"| G
    G -->|"valid text request"| H
    G -->|"invalid"| I
    G -->|"valid web request"| J
```

</details>

### Three outcomes for one message

`10-12 cm` publishes the midpoint 11 directly. A delivery with no tool triggers a question. A complete request for nippers sends a command to the controller and an acknowledgment to the user.

[![ROS 2 · Measurements, clarifications and tool commands](docs/architecture/runtime.svg)](docs/architecture/runtime.svg)

<details>
<summary>View detailed flow · Mermaid</summary>

```mermaid
flowchart TB
    A(["/tool_chat/in · Non-empty String"])
    B{"parse_length_cm · Entire input is a number or range?"}
    C(["/zeus/float/length_val · 10–12 cm gives 11.0 cm"])
    D["ToolChatEngine · Extract mode, tool and section"]
    E{"command_payload · Known mode and tool · section 0–6"}
    F["/zeus/string/llm_cmd · JSON · mode, tool, section"]
    G(["No command · Ask for a valid tool or mode"])
    H(["/tool_chat/out · Reply to the user"])
    classDef source fill:#f3f7fb,stroke:#96b9de,color:#18324e,stroke-width:2px
    class A source
    classDef operation fill:#e0eaf5,stroke:#709fd2,color:#18324e,stroke-width:2px
    class D,F operation
    classDef decision fill:#bdd3ea,stroke:#3c7bbe,color:#162d46,stroke-width:2px
    class B,E,G decision
    classDef result fill:#22466d,stroke:#22466d,color:#ffffff,stroke-width:2px
    class C,H result
    A -->|"on_text"| B
    B -->|"full match"| C
    B -->|"other text"| D
    D -->|"parsed fields"| E
    E -->|"valid"| F
    E -->|"invalid"| G
    F -->|"acknowledgement"| H
    G -->|"clarification"| H
```

</details>

<details>
<summary>Component interfaces and source files</summary>

| Component | Input | Output and design decision |
| --- | --- | --- |
| [Text node](llm_node/llm_node/ros2_chat_node.py) | String on `/tool_chat/in` | Only an entire length expression becomes a Float32 measurement. A tool name containing digits stays on the intent path. |
| [Validator](llm_node/llm_node/commands.py) | Parsed intent | Normalize aliases and reject out-of-range sections. A delivery needs a known tool. |
| [Web application](llm_node/llm_node/app_node.py) | Session and request | Track outstanding tools, validate the command and publish to the AIoT controller. |

[`commands.py`](llm_node/llm_node/commands.py) · [`ros2_chat_node.py`](llm_node/llm_node/ros2_chat_node.py) · [`app_node.py`](llm_node/llm_node/app_node.py)

</details>

## Quick start

<details>
<summary>Get this branch</summary>

```bash
git clone --branch main --single-branch https://github.com/KIM-WAN-TAE/ros2-tool-assistant.git
cd ros2-tool-assistant
```

</details>

**Python 3.12** · From the repository root

```bash
python3 -m unittest discover -s tests -v
```

Expect `OK` after 5 tests. The parser leaves `M3` for intent detection and converts `10~12cm` to 11 cm.

### Run the full workflow

With the model and environment below, run `colcon build --packages-select llm_node`, then `source install/setup.bash` in the ROS 2 workspace. Start `ros2 run llm_node ros2_chat_node` with the controller disconnected. Send a length on `/tool_chat/in` and monitor `/zeus/float/length_val`.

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
