# -*- coding: utf-8 -*-

import json, os, sys, warnings

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=FutureWarning)
import rclpy
from rclpy.node import Node
from std_msgs.msg import String, Float32
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy

if __package__:
    from .commands import command_payload, parse_length_cm
    from .llm_inference import ToolChatEngine
else:
    from commands import command_payload, parse_length_cm
    from llm_inference import ToolChatEngine

QOS_LATCED = QoSProfile(
    history=HistoryPolicy.KEEP_LAST,
    depth=10,
    reliability=ReliabilityPolicy.RELIABLE,
    durability=DurabilityPolicy.TRANSIENT_LOCAL,  # latched 유사
)
QOS_RELIABLE = QoSProfile(
    history=HistoryPolicy.KEEP_LAST,
    depth=10,
    reliability=ReliabilityPolicy.RELIABLE,
    durability=DurabilityPolicy.VOLATILE,
)


class ToolChatNode(Node):
    def __init__(self):
        super().__init__("tool_chat_node")

        self.declare_parameter(
            "model_path", os.getenv("MODEL_PATH", "models/assistant.gguf")
        )
        self.declare_parameter(
            "mode_rag_jsonl_path", os.getenv("MODE_RAG_JSONL", "rule.jsonl")
        )
        self.declare_parameter("faiss_index_path", "./faiss_index_ros")
        self.declare_parameter("use_gpu_llama", True)
        self.declare_parameter("engine_verbose", True)

        model_path = self.get_parameter("model_path").get_parameter_value().string_value
        mode_rag_jsonl = (
            self.get_parameter("mode_rag_jsonl_path").get_parameter_value().string_value
        )
        faiss_index_path = (
            self.get_parameter("faiss_index_path").get_parameter_value().string_value
        )
        use_gpu_llama = (
            self.get_parameter("use_gpu_llama").get_parameter_value().bool_value
        )
        engine_verbose = (
            self.get_parameter("engine_verbose").get_parameter_value().bool_value
        )

        self.sub_in = self.create_subscription(
            String, "/tool_chat/in", self.on_text, QOS_LATCED
        )
        self.pub_cmd = self.create_publisher(
            String, "/zeus/string/llm_cmd", QOS_RELIABLE
        )
        self.pub_out = self.create_publisher(String, "/tool_chat/out", QOS_RELIABLE)
        self.pub_length = self.create_publisher(
            Float32, "/zeus/float/length_val", QOS_LATCED
        )

        self.get_logger().info("ToolChatNode initializing...")

        try:
            self.engine = ToolChatEngine(
                model_path=model_path,
                mode_rag_jsonl_path=mode_rag_jsonl,
                faiss_index_path=faiss_index_path,
                use_gpu_llama=use_gpu_llama,
                verbose=engine_verbose,
            )
            assert hasattr(self.engine, "generate_speech")
        except Exception as e:
            self.get_logger().error(f"ToolChatEngine 초기화 실패: {e}")
            rclpy.shutdown()
            sys.exit(1)

        self.get_logger().info(
            "ToolChatNode is up. Sub:/tool_chat/in  Pub:/zeus/string/llm_cmd, /tool_chat/out, /zeus/float/length_val"
        )

    def on_text(self, msg: String):
        user_text = (msg.data or "").strip()
        if not user_text:
            return

        # 1) cm 길이 우선 파싱 및 퍼블리시
        val_cm = parse_length_cm(user_text)
        if val_cm is not None:
            out = Float32()
            out.data = float(val_cm)  # cm
            self.pub_length.publish(out)
            self.get_logger().info(f"[LENGTH_CM] {out.data:.3f} cm")
            # 길이 테스트 전용이면 조기 종료
            return

        # 2) 이하 기존 LLM 기반 플로우
        self.get_logger().info(f"[IN] {user_text}")

        parsed = self.engine.parse_and_infer(user_text)
        payload = command_payload(parsed)
        if payload is None:
            self._publish_out("명령과 사용할 공구를 다시 말씀해 주세요.")
            return
        self._publish_cmd(payload)
        self._publish_out(f"{payload['mode']} 명령을 전달했습니다.")

    def _publish_cmd(self, obj: dict):
        msg = String()
        msg.data = json.dumps(obj, ensure_ascii=False)
        self.pub_cmd.publish(msg)
        self.get_logger().info(f"[CMD] {msg.data}")

    def _publish_out(self, text: str):
        msg = String()
        msg.data = text
        self.pub_out.publish(msg)
        self.get_logger().info(f"[OUT] {text}")


def main(args=None):
    rclpy.init(args=args)
    node = ToolChatNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
