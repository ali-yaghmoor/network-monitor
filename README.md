# network-monitor

Polls Cisco switches for interface statistics and pushes them to CloudWatch as custom metrics. Lets you build dashboards and alarms on your on-prem network hardware without buying dedicated NMS software.

Came out of a frustration with not having good visibility into interface errors on our core switches without logging into each device manually.

## Architecture

```mermaid
graph LR
    subgraph On-Prem
        SW1[core-sw-01\nCisco IOS]
        SW2[core-sw-02\nCisco IOS]
    end

    subgraph This Script
        MON[monitor.py\nNetmiko SSH]
    end

    subgraph AWS
        CW[CloudWatch\nCustom Metrics]
        DASH[CloudWatch\nDashboard]
        ALARM[CloudWatch\nAlarms]
    end

    SW1 -->|SSH show interfaces| MON
    SW2 -->|SSH show interfaces| MON
    MON -->|PutMetricData| CW
    CW --> DASH
    CW --> ALARM
```

## Metrics pushed

All metrics go to the `NetworkDevices` namespace with `Device` and `Interface` dimensions.

| Metric | Description |
|---|---|
| `InputErrors` | Input errors on the interface |
| `OutputErrors` | Output errors on the interface |
| `InputPackets` | Total input packets |
| `OutputPackets` | Total output packets |

## Setup

**1. Install dependencies**
```bash
pip install -r requirements.txt
```

**2. Edit `devices.yaml`** with your device list. Don't commit this file if it has real credentials.

**3. IAM permissions needed**
```json
{
  "Effect": "Allow",
  "Action": ["cloudwatch:PutMetricData"],
  "Resource": "*"
}
```

**4. Run it**
```bash
python monitor.py
```

For continuous monitoring, run this on a schedule — cron every 5 minutes works well:
```
*/5 * * * * /path/to/venv/bin/python /path/to/monitor.py
```

**5. Import the dashboard**

In the CloudWatch console, go to Dashboards → Create dashboard → Actions → View/edit source, then paste the contents of `dashboard.json`. Update the device and interface names to match your environment.

## Notes

- Uses TextFSM templates built into Netmiko to parse `show interfaces` output — tested on IOS 15.x and 16.x
- CloudWatch custom metrics cost ~$0.30/metric/month — on a switch with 48 interfaces that's about $57/month if you push all 4 metrics. Filter to just the interfaces you care about if cost is a concern.
- TODO: add a CloudWatch alarm that triggers when InputErrors exceeds threshold
