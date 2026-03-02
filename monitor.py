import yaml
import boto3
from netmiko import ConnectHandler

cloudwatch = boto3.client("cloudwatch", region_name="ca-central-1")


def load_devices(path):
    with open(path) as f:
        return yaml.safe_load(f)["devices"]


def get_interface_stats(device):
    conn = ConnectHandler(
        device_type=device["device_type"],
        host=device["host"],
        username=device["username"],
        password=device["password"],
    )
    # grab interface counters in structured format
    output = conn.send_command("show interfaces", use_textfsm=True)
    conn.disconnect()
    return output


def push_metrics(device_name, interfaces):
    metrics = []
    for iface in interfaces:
        if not isinstance(iface, dict):
            continue
        name = iface.get("interface", "")
        dimensions = [
            {"Name": "Device", "Value": device_name},
            {"Name": "Interface", "Value": name},
        ]
        for metric, field in [
            ("InputErrors", "input_errors"),
            ("OutputErrors", "output_errors"),
            ("InputPackets", "input_packets"),
            ("OutputPackets", "output_packets"),
        ]:
            val = iface.get(field)
            if val is not None:
                try:
                    metrics.append({
                        "MetricName": metric,
                        "Dimensions": dimensions,
                        "Value": float(val),
                        "Unit": "Count",
                    })
                except (ValueError, TypeError):
                    pass

    if metrics:
        # cloudwatch limit is 1000 metrics per put, batch to be safe
        for i in range(0, len(metrics), 20):
            cloudwatch.put_metric_data(
                Namespace="NetworkDevices",
                MetricData=metrics[i:i + 20],
            )


def main():
    devices = load_devices("devices.yaml")
    for device in devices:
        name = device["name"]
        print(f"polling {name}...")
        try:
            stats = get_interface_stats(device)
            push_metrics(name, stats)
            print(f"  pushed {len(stats)} interface(s) to CloudWatch")
        except Exception as e:
            print(f"  failed: {e}")


if __name__ == "__main__":
    main()
