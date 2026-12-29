**한국어** · [English](README.en.md)　 /　[전체 프로젝트](https://github.com/KIM-WAN-TAE?tab=repositories)　 /　[CI](https://github.com/KIM-WAN-TAE/ros2-tool-assistant/actions/workflows/checks.yml)

# 한국어 공구 전달 도우미 | ROS 2

## 언제 사용하나요?

음성이나 웹으로 공구 전달 로봇에 지시할 때 씁니다. 공구 이름에 들어 있는 숫자와 실제 길이를 구별하고, 실행에 필요한 정보가 모였을 때만 제어기에 명령을 보냅니다.

> **예시** · “M3 가져다줘”의 3은 길이가 아닙니다. `10-12 cm`처럼 단위가 붙은 범위는 중간값인 11 cm로 처리합니다. 공구가 빠진 “가져다줘”에는 어떤 공구인지 다시 묻습니다.

## 핵심 기능과 동작 원리

| 기능별 코드 | 처리 방식과 결과 |
| --- | --- |
| [길이 판별](llm_node/llm_node/commands.py#L84-L96) | `parse_length_cm()`이 입력 전체가 숫자나 길이 범위인지 검사합니다. 맞으면 언어 모델을 거치지 않고 길이 토픽으로 보냅니다. |
| [요청 해석](llm_node/llm_node/llm_inference.py#L446-L514) | 문장에서 동작과 도구를 찾습니다. “니뻐”처럼 다르게 발음한 공구 이름도 `nipper`로 통일합니다. |
| [명령 검증](llm_node/llm_node/commands.py#L99-L116) | `command_payload()`가 작업 모드와 필수값을 확인합니다. 전달할 도구가 없으면 명령을 발행하지 않습니다. |

**주요 기여** · 길이와 작업 명령의 경로를 나누고 웹·텍스트 입력에서 같은 검증 규칙을 사용하도록 했습니다. 모터 제어는 외부 노드가 담당합니다.

[아키텍처](#system-architecture) · [빠른 실행](#빠른-실행)

## System architecture

**Is the user giving a measurement or asking for a tool?** A text input such as “12 cm” goes straight to the length topic. “M3” goes to the tool parser because it contains a letter. Both interfaces validate the command before the text node sends it to ZEUS or the web app sends it to AIoT.

[![Text and web command routing](docs/architecture/system.svg)](docs/architecture/system.svg)

<details>
<summary>View the Mermaid diagram</summary>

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
    classDef source fill:#f2f5f9,stroke:#728399,color:#2b435e,stroke-width:2px
    class A,B source
    classDef operation fill:#ebf4ff,stroke:#447bbc,color:#123f77,stroke-width:2px
    class D,F operation
    classDef decision fill:#fff5dc,stroke:#b7761a,color:#7a4505,stroke-width:2px
    class C,G,I decision
    classDef result fill:#e4f7f1,stroke:#238270,color:#085949,stroke-width:2px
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

<details>
<summary>Component interfaces and source files</summary>

| Component | Input | Output and design decision |
| --- | --- | --- |
| [Text node](llm_node/llm_node/ros2_chat_node.py) | String on `/tool_chat/in` | Only an entire length expression becomes a Float32 measurement. A tool name containing digits stays on the intent path. |
| [Validator](llm_node/llm_node/commands.py) | Parsed intent | Normalize aliases and reject out-of-range sections. A delivery needs a known tool. |
| [Web application](llm_node/llm_node/app_node.py) | Session and request | Track outstanding tools, validate the command and publish to the AIoT controller. |

[`commands.py`](llm_node/llm_node/commands.py) · [`ros2_chat_node.py`](llm_node/llm_node/ros2_chat_node.py) · [`app_node.py`](llm_node/llm_node/app_node.py)

</details>

### Text request lifecycle

**What happens if a delivery request omits the tool?** The text node asks for clarification on `/tool_chat/out` and sends no robot command. A valid request produces both a command and a reply. A numeric range takes a shorter path and publishes its midpoint.

[![Text callback outcomes](docs/architecture/runtime.svg)](docs/architecture/runtime.svg)

<details>
<summary>View the Mermaid diagram</summary>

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
    classDef source fill:#f2f5f9,stroke:#728399,color:#2b435e,stroke-width:2px
    class A source
    classDef operation fill:#ebf4ff,stroke:#447bbc,color:#123f77,stroke-width:2px
    class D,F operation
    classDef decision fill:#fff5dc,stroke:#b7761a,color:#7a4505,stroke-width:2px
    class B,E,G decision
    classDef result fill:#e4f7f1,stroke:#238270,color:#085949,stroke-width:2px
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

## 빠른 실행

<details>
<summary>이 브랜치 내려받기</summary>

```bash
git clone --branch main --single-branch https://github.com/KIM-WAN-TAE/ros2-tool-assistant.git
cd ros2-tool-assistant
```

</details>

**Python 3.12** · 저장소 루트에서 실행합니다.

```bash
python3 -m unittest discover -s tests -v
```

5개 테스트가 통과하면 `OK`가 표시됩니다. `M3`는 길이가 아니며, `10~12cm`는 11 cm로 처리합니다.

### 실제 구동 조건과 순서

아래 환경변수와 모델을 준비하고 ROS 2 작업 공간에서 `colcon build --packages-select llm_node` 후 `source install/setup.bash`를 실행합니다. `ros2 run llm_node ros2_chat_node`를 켜고 제어기를 분리한 상태에서 `/tool_chat/in`에 길이를 보내 `/zeus/float/length_val`을 확인합니다.

## 모델을 띄우지 않고 명령 검증하기

첫 번째 None은 길이 해석을 건너뛰었다는 뜻입니다. 마지막 None은 전달할 도구가 없어 발행을 보류한다는 뜻입니다.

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

## 명령 처리

| 입력 | 처리 결과 |
| --- | --- |
| `10~12cm` | 범위의 중간값 11을 길이 토픽에 발행 |
| `M3` | 측정 경로를 통과하지 않고 언어 처리기로 전달 |
| `DELIVER`와 도구 `니뻐` | 별칭을 정규화해 `{"mode":"DELIVER","tool":"nipper","section":0}` 생성 |
| 도구 없는 전달 요청 | 제어 메시지 발행을 보류하고 재질문 |

[로컬 추론 엔진](llm_node/llm_node/llm_inference.py)은 마지막 절에서 작업을, 전체 문장에서 도구를 찾습니다. 규칙과 문서 검색으로 판단하기 어려운 경우 로컬 GGUF 모델을 사용합니다. [공통 모듈](llm_node/llm_node/commands.py)에서 모드와 구역을 검증합니다.

## 두 가지 실행 경로

- [웹 UI](llm_node/llm_node/app_node.py)는 `/aiot/string/llm_cmd`를 사용합니다. 진행 중인 작업을 기억하고 사용 중인 공구를 반납할지 확인합니다.
- [텍스트 노드](llm_node/llm_node/ros2_chat_node.py)는 `/tool_chat/in`을 구독하고 `/zeus/string/llm_cmd` 또는 `/zeus/float/length_val`로 분기합니다.

ROS 2 워크스페이스에서 `colcon build --packages-select llm_node` 후 `source install/setup.bash`를 실행합니다. `MODEL_PATH`와 `MODE_RAG_JSONL`을 지정하고 `ros2 run llm_node app_node` 또는 `ros2 run llm_node ros2_chat_node` 중 하나를 실행합니다. 모델과 로봇 컨트롤러는 별도입니다. llama-cpp-python, PyTorch, LangChain, FAISS와 웹 의존성이 필요합니다. 아래 테스트는 규칙과 메시지 형식만 확인합니다.
