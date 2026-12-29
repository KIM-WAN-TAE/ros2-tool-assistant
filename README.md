**한국어** · [English](README.en.md)　 /　[전체 프로젝트](https://github.com/KIM-WAN-TAE)　 /　[CI](https://github.com/KIM-WAN-TAE/ros2-tool-assistant/actions/workflows/checks.yml)

# 한국어 공구 전달 도우미 | ROS 2

“니퍼 가져다줘”는 공구 전달 요청이고, “10 점 6 센티”는 측정값입니다. “M3”처럼 숫자가 붙은 공구 이름을 길이로 오인하지 않도록 수치 입력과 작업 명령을 분리했습니다.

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


## 로컬 검증

```bash
python3 -m unittest discover -s tests -v
```
