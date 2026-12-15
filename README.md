# Smart Parking Management

AAI/CPE/EE 551 · Fall 2026

Drivers can check the last recorded free-space count and estimate the fee for a stay. Parking operators can compare hourly utilization forecasts by lot and weekday. The Jupyter notebook demonstrates both workflows and evaluates forecast error on a held-out week.

## Files

| Path | Purpose |
| --- | --- |
| `main.ipynb` | Entry point for availability, fee quotes, hourly forecasts and evaluation |
| `models.py` | Parking lot and observation objects, occupancy calculations and fee rules |
| `data_io.py` | CSV loading, schema checks and source-row error messages |
| `analysis.py` | Pandas tables, most recent observations, weekday profiles and holdout scoring |
| `plots.py` | Matplotlib chart of expected hourly utilization |
| `generate_data.py` | Regenerates the bundled CSVs with seed 551 |
| `data/lots.csv`, `data/occupancy.csv` | Fictional lot configurations and hourly occupancy observations |
| `tests/test_parking.py` | Functional tests for pricing, availability, data validation and forecasts |
| `requirements.txt` | Python package requirements |

## Setup and run

Use **Python 3.12**, the version used to develop and check this project. Install it with your operating system's installer if necessary. Download and extract the repository ZIP or clone the public repository. Open the folder in VS Code if editing the supporting Python modules. In a terminal, change to the directory containing `main.ipynb` and `requirements.txt`. Keep the `data` folder alongside the notebook.

### macOS Terminal

Run these commands from the project folder.

```bash
python3.12 --version
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m ipykernel install --user --name smart-parking --display-name "Python (Smart Parking)"
.venv/bin/python -m pytest -q
.venv/bin/python -m jupyterlab
```

### Windows PowerShell

Run these commands from the project folder. Calling the environment's Python directly works without changing the shell's activation policy.

```powershell
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m ipykernel install --user --name smart-parking --display-name "Python (Smart Parking)"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m jupyterlab
```

### In JupyterLab

1. In the file browser, open `main.ipynb`. Select **Kernel → Change Kernel → Python (Smart Parking)** if prompted or if another kernel is active.
2. Choose **Kernel → Restart Kernel and Run All Cells**. The first code cell should load 1,176 observations. The next table shows the observation timestamp, capacity, occupied spaces, available spaces and utilization for each lot.
3. In **Parking fee**, the default stay is 09:00 to 11:20. The quote should show **$10.50** for CAMPUS. To check a boundary, change the exit to `2026-12-07 10:00` and run that cell with Shift+Enter. The expected quote is **$3.50**. Changing the exit to precede the entry should produce an invalid-stay message.
4. In **Expected busy hours**, the default CAMPUS forecast should peak at **11:00 (93.2%)**. Change `forecast_lot_id` to `"STATION"` and rerun the cell to compare. Use an ISO date after the last date in the dataset. Unsupported hours are absent from the profile.
5. The final cell should report **2.80 percentage points** of mean absolute error and **196/196** holdout observations covered. These results describe the supplied synthetic data only.

## Data source and assumptions

Both CSVs are **AI-generated synthetic data** for this reference implementation. An AI-authored generator creates fictional lots and deterministic observations. No external dataset or personal data is used.

- `lots.csv` contains `lot_id`, integer `capacity` and integer `rate_cents` per started hour. Fictional rates are $3.50 for CAMPUS and $4.50 for STATION.
- `occupancy.csv` contains `lot_id`, local `timestamp` in `YYYY-MM-DD HH:MM` format and integer `occupied`. There is one observation per lot per hour from 07:00 to 20:00 between October 26 and December 6, 2026. The simulated local clock has no timezone conversions.
- Availability is capacity minus occupancy. Utilization is occupied spaces divided by capacity. The availability table reflects the latest observation per lot.
- The billing example assumes a flat fee per started hour, with zero or negative stays treated as invalid. Each quote uses local clock times and stores money in cents.
- The forecast uses average historical utilization by lot, weekday and hour. The last seven days are excluded from training during evaluation. The peak is the first hour with the day's highest predicted utilization. The model estimates typical patterns and uses no holiday or event inputs.
- To recreate the two bundled CSVs, run `.venv/bin/python generate_data.py` on Mac or `.\.venv\Scripts\python.exe generate_data.py` on Windows. This replaces the project's two data files.

## Part 1 requirements

| # | Requirement | Location |
| --- | --- | --- |
| 1 | Two related classes with constructors, attributes, methods and instances | `ParkingSnapshot` contains a `ParkingLot` in `models.py`. The dataclass-generated constructors initialize validated fields. `load_parking_data` creates both types. |
| 2 | At least two meaningful functions | `latest_availability`, `fit_hourly_profile` and `validate_forecast` in `analysis.py`. |
| 3 | Two advanced libraries | Pandas reads CSVs, groups observations and joins holdout predictions. Matplotlib visualizes expected hourly utilization and its peak. |
| 4 | Distinct exception scenarios and at least two functional tests | `data_io.py` handles file and record errors. The notebook handles invalid fee and forecast input. Pytest covers missing files, invalid rows, fee boundaries, availability and forecasting. |
| 5 | Data I/O | `data_io.py` reads both CSV files. `generate_data.py` writes them. |
| 6 | Two loops and two conditionals | `load_parking_data` loops over lot and observation rows, checking duplicate IDs, unknown lots, hourly timestamps and duplicate observations. |
| 7 | Two mutable and two immutable types | Lot dictionary, snapshot list and seen-key set. Lot strings, integer cents and tuple keys. |
| 8 | String representation and another overload | `ParkingSnapshot.__str__` shows availability. `ParkingSnapshot.__len__` returns occupied spaces. |
| 9 | Headers, docstrings and comments | Python modules have course and purpose headers. Classes, methods and functions have docstrings. Comments document validation order and simulated demand. |
| 10 | Appropriate use of `__name__` | The `generate_data.py` entry-point guard keeps imports from writing files. |

## Part 2 requirements

| Component | Location |
| --- | --- |
| Comprehension | `snapshots_to_frame` builds records from model instances. |
| Standard-library module | `pathlib`, `datetime`, `dataclasses`, `csv` and `random` handle file paths, models, times and synthetic generation. |
| Generator expression | `generate_data` streams configuration tuples to the CSV writer. |
| Set operations | `read_required_csv` uses set subtraction to report missing columns. |

## Grading rubric and team fields

| Rubric area | Evidence |
| --- | --- |
| Correctness and requirements (50) | The notebook runs representative availability, pricing and forecast examples. Pytest validates the logic and edge cases. The two requirements tables map the code to Parts 1 and 2. |
| Code quality (20) | The notebook coordinates separate model, I/O, analytics and plotting modules. Names, module headers and docstrings explain their roles. |
| Documentation and presentation (20) | The setup commands, dataset provenance, expected outputs and rubric mapping are above. Team details and video are pending. |

### Group members and contributions

Fill in only verified details and actual contributions. The assignment requires equal participation and at least five meaningful repository commits per group member.

| Member | Stevens email | Stevens ID | Main contributions |
| --- | --- | --- | --- |
| Pending | Pending | Pending | Pending |
| Pending | Pending | Pending | Pending |

## Project Video

Unlisted YouTube link pending.

For a 3½-minute recording, use about 90 seconds to introduce the driver and operator workflows, then about two minutes for a live run. Show the latest availability table, change one fee input, switch lots in the forecast and briefly explain how the imported modules process the CSVs. Show the program running on screen and verify the final link while signed out.

## Course submission status

This is an **AI-authored reference implementation** built from the topic summary and course handout. The original group proposal was unavailable. The handout prohibits AI use for project design. The repository, group contributions and live recording need to reflect the group's own work and course permissions. The due date listed in the handout is December 16, 2026. The final Canvas submission is one public GitHub repository link per group.
