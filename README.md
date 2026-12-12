# HORUS - PoC: detecting GPS spoofing from tower time deviation

A proof of concept showing that a GPS spoofing attack produces a clear
deviation in a cell tower's time synchronization (PTP offset), and that a
simple detector can catch it within seconds.

## Method

1. Generate a normal PTP offset signal: a stable value around 0.04 ms with
gaussian noise, slow random-walk drift and rare measurement outliers.
2. Inject a **sudden** attack at minute 30: a jump to 50 ms lasting 15
minutes, followed by a gradual recovery to normal.
3. Run a simple detector: rolling median with a MAD-based threshold, requiring
3 consecutive samples above the threshold before raising an alert.
4. Measure detection latency and the number of false alarms before the attack.

## Result

|Measurement|Value|
|-|-|
|Normal offset|\~0.04 ms|
|Offset during attack|\~50 ms|
|Detection latency|10 s|
|False alarms before attack|0|

!\[figure](figures/horus\_poc\_sudden.png)

## Run it

```
pip install -r requirements.txt
python horus\_sudden\_poc.py
```

Or open `HORUS\_sudden\_PoC.ipynb` in Google Colab and run the cell.

Configurable: `--jump-ms`, `--attack-start`, `--attack-length`, `--duration`,
`--interval`, `--seed`, `--csv`, `--out`.

## Files

* `horus\_sudden\_poc.py` - signal generator, detector and plot in one file.
* `HORUS\_sudden\_PoC.ipynb` - the same code as a single Colab cell.
* `data/telemetry\_sudden.csv` - a generated sample of the signal.
* `figures/horus\_poc\_sudden.png` - the resulting figure.
* `requirements.txt` - dependencies (matplotlib).

## Limitations

* The data is **simulated**, not recorded from a real tower.
* The attack model is simplified (a single constant jump), not a real
over-the-air or network attack.
* The numbers come from one run with seed = 42, not a statistical rate over
many runs.

