"""Read-only diagnostic for the robo-vision telemetry topics."""
import argparse
import json
from dataclasses import asdict
from types import SimpleNamespace
from typing import Any

from lib_ros import MockBackend, RosClient

TOPIC = "/robo_vision/detections"


def probe(ros: RosClient) -> dict[str, Any]:
    """Report graph and local client health without changing application state."""
    return {"topics": [asdict(item) for item in ros.topics()],
            "health": asdict(ros.health())}


def decode_detections(message: Any) -> list[Any]:
    """Decode the existing detection topic JSON contract."""
    value = json.loads(message.data)
    if not isinstance(value, list):
        raise ValueError("detections must be a JSON list")
    return value


def self_test() -> None:
    backend = MockBackend({TOPIC: "std_msgs/msg/String"})
    with RosClient(backend=backend) as ros:
        values = []
        with ros.subscribe(TOPIC, lambda msg: values.append(decode_detections(msg))):
            backend.emit(TOPIC, SimpleNamespace(data='[{"id": 7}]'))
            ros.spin_once(0)
        assert values == [[{"id": 7}]]
        assert probe(ros)["health"]["messages_received"] == 1
        assert probe(ros)["topics"][0]["name"] == TOPIC


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--read", action="store_true", help="Read one detection message")
    parser.add_argument("--timeout", type=float, default=5.0)
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    with RosClient(node_name="robo_vision_probe") as ros:
        result = probe(ros)
        if args.read:
            result["detections"] = decode_detections(
                ros.read(TOPIC, message_type="std_msgs/msg/String", timeout=args.timeout))
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
