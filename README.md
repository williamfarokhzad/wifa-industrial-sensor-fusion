# Industrial Sensor Fusion | WIFA Robotics Learn Lab 495

A camera calls a part good, but the scale says it is too light. Should the inspection system trust either signal on its own? This lab compares three transparent decision rules on the same twelve labeled, deliberately synthetic parts. It evaluates inspection decisions offline; it does not connect to a camera, a scale, a PLC, or a production line.

Companion lesson: [Industrial Sensor Fusion](https://wifarobotics.com/learn/industrial-sensor-fusion/).

## Run locally

Requires Python 3.9 or newer. No packages, network, or hardware are needed.

```sh
python3 -m unittest discover -s tests -v
python3 fusion.py examples/parts.csv --trace /tmp/wifa-fusion-decisions.csv
```

The command prints the JSON totals. The optional CSV trace records the truth, each rule's decision, and the fused decision's reason for each part. To reproduce the checked-in outputs:

```sh
python3 fusion.py examples/parts.csv --trace results/decisions.csv > results/summary.json
```

## Decision rules

| Signal | Accept | Reject | Review otherwise |
| --- | --- | --- | --- |
| Camera score (larger means more consistent with a good part) | ≥ 0.80 | ≤ 0.20 | Between the thresholds, or missing |
| Weight in grams (nominal 100 g) | 98–102 inclusive | Below 95 or above 105 | Guard bands, or missing |

The fused rule acts only when both channels give the same decisive answer. It sends a part to manual review for missing data, an uncertain reading, or two decisive but different answers, in that order. Blank fixture cells mean missing; nonnumeric, nonfinite, and out-of-range readings are invalid inputs rather than missing sensor observations.

These are teaching thresholds, not production limits; the camera score is not assumed to be a calibrated probability. The labels in `examples/parts.csv` are annotations for the experiment and are not inputs to the decision rules.

## What happens on this fixture?

| Rule | Correct accepts | Correct rejects | False accepts | False rejects | Reviews | Cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Camera only | 3 | 4 | 2 | 1 | 2 | 25 |
| Weight only | 5 | 3 | 2 | 0 | 2 | 22 |
| Both agree | 2 | 2 | 1 | 0 | 7 | 17 |

A false accept means passing a bad part; a false reject means rejecting a good one. The example charges 10 units per false accept, 3 per false reject, 1 per manual review, and 0 per correct automatic decision. A review is an unresolved decision, not a counted success. Fusion leaves seven out of twelve parts for review: three disagreements, two missing readings, and two uncertain readings. It also passes the bad `both-miss` part: even perfect agreement can be wrong.

The fixture is constructed to expose failure modes, not sampled from a factory. Neither the counts nor the cost demonstrate real accuracy, production savings, or safe operation. If manual review cost 3 units instead of 1, the given observations would yield cost 31 for fusion and 26 for weight alone. For an extension, treat review costs as variables, and compare the rules with a separately labeled holdout set before drawing conclusions.

![Decision flow: missing data, uncertainty and disagreement each require review; agreement is necessary but may still be wrong](docs/decision-flow.svg)
