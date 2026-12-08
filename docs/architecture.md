# Application Map & Decision Log

Your reference for how the app fits together and **why** it is built this way.
Check the [Decision Log](#5-decision-log) before you make a structural choice, so you don't contradict an earlier one.
When you make a new decision, add a row to it. When you reverse one, mark the old row *Superseded* instead of deleting it, so you keep a record of why it changed.

Last full review against the code: **2026-12-08** (worker scaling/normalization only)

---

## 1. Big picture

```
  ┌──────────┐   HTTP + cookie    ┌───────────────────┐
  │  Client  │ ─────────────────▶ │  server/ (Node)   │
  │ (none    │                    │  Express 5 API    │
  │  yet)    │                    └─────┬───────┬─────┘
  └──────────┘                writes file│       │ INSERT files + processing_jobs
                                         ▼       ▼
                                 ┌────────────┐ ┌──────────────────────┐
                                 │ UPLOAD_DIR │ │  PostgreSQL          │
                                 │ (disk)     │ │  (single shared DB)  │
                                 └─────▲──────┘ └──────────▲───────────┘
                                 reads │                   │ polls every 5s,
                                       │                   │ claims job, writes results
                                 ┌─────┴───────────────────┴──┐
                                 │  worker/ (Python)          │
                                 │  job runner → HANDLERS     │
                                 └────────────────────────────┘
```

- The **server** never does audio work. It stores the upload and creates a job row.
- The **worker** never talks to the client. It reads jobs from the DB and writes results back to it.
- The **database** is the only channel between the two. There is no message queue: `processing_jobs` acts as the queue.

---

## 2. File map

### server/ (Node 22, Express 5, CommonJS)

| File | Role |
|---|---|
| `src/index.js` | App entry point. Mounts `/auth`, `/users`, `/files` and the final error handler (500). |
| `src/config.js` | Resolves `UPLOAD_DIR` (default `server/uploads`) and creates it. |
| `src/db.js` | Shared `pg` Pool. Throws if `DATABASE_URL` is missing. |
| `src/middleware/requireAuth.js` | Cookie → SHA-256 → session lookup → sets `req.user = {id, username}`. |
| `src/routes/auth.js` | register / login / logout / me |
| `src/routes/user_info.js` | change username / password |
| `src/routes/files.js` | multer upload → `upload_audio` model |
| `src/models/*.js` | Raw parameterized SQL. Always return `[result, outcome]`. |
| `src/services/tokenService.js` | Generates a token and hashes it. |
| `src/utils/user_tools.js` | Validation and argon2 helpers. |
| `src/utils/asyncHandler.js` | Wrapper for async routes (not strictly needed in Express 5). |

### worker/ (Python 3.12)

| File | Role | Status |
|---|---|---|
| `worker.py` | Poll loop. Claims the oldest `pending` job and dispatches it through `HANDLERS`. | working |
| `handlers.py` | One function per `job_type`, plus the `HANDLERS` dict. | `audio_upload` working; `spect_gen` partial |
| `audio.py` | Loads audio with librosa, gets the duration, runs the STFT. | working |
| `scaling.py` | Amplitude scaling functions with the signature `(S, params)`, the `check_if_num` helper, and the `MIN_/MAX_/DEFAULT_` constants for `power` and `gamma`. | `linear`, `power`, `decibel`, `log` done; dispatch dict in progress |
| `normalization.py` | `normalize(S, method)`: `"max"`, `"min-max"`, `"l1"`, `"l2"` (whole-matrix). `check_if_str` is kept for a planned refactor. | written; not called yet; no opt-out case |
| `visualization.py` | matplotlib rendering. | stub (empty body) |
| `error.py` | `JobError` hierarchy (codes mirror `error_codes` in seed.sql). | done |
| `config.py` | Loads `DATABASE_URL` and `UPLOAD_DIR` from `.env`. | working |

### db/ and docs/

| File | Role |
|---|---|
| `db/schema.sql` | The whole schema (there are no migrations). |
| `db/seed.sql` | `role` id 1 and the `error_codes` rows. |
| `docs/schema.md` | Mermaid ER diagram. **Update it whenever schema.sql changes.** |
| `docs/architecture.md` | This file. |

---

## 3. Lifecycles

### Upload (`POST /files/upload`), working

1. `requireAuth` checks the cookie and sets `req.user`.
2. multer saves the file to `UPLOAD_DIR` as `audio-<32 hex>`.
3. One transaction inserts a `files` row and a `processing_jobs` row with `job_type='audio_upload'`.
4. If the DB step fails, the server deletes the file from disk.
5. The worker claims the job, loads the audio, inserts an `audio_files` row (sample_rate, duration), and sets the job to `done`.

### Spectrogram (`spect_gen`), in progress

```
job.parameters (JSONB)
   │
   ▼
[1 Analysis]  audio.generate_spectrogram → complex STFT          ✅ exists
   │
   ▼
[2 Magnitude] numpy.abs(stft)                                    ⬜ not wired
   │
   ▼
[2b Normalize] normalization.normalize(S, method), default "max" 🟡 written, not wired
   │
   ▼
[3 Scaling]   SCALERS[method](S, params) → displayed values      🟡 all 4 methods done, dict in progress
   │
   ▼
[4 Render]    visualization.generate_spectrogram_visualization   ⬜ stub
   │
   ▼
[5 Save]      files + chart_files + spectrogram + stft rows,     ⬜ not started
              processing_jobs.result_file_id, status='done'
```

No server route creates `spect_gen` jobs yet.

### Job status machine

```
pending ──claim──▶ processing ──▶ done
                        └───────▶ failed (error_code + error_message)
```

---

## 4. Data model (summary)

Full diagram: [schema.md](schema.md).

- **Users and auth:** `role`, `users`, `sessions` (stores only the token *hash*), `audit_log`.
- **Files use table-per-subtype:** `files` is the base table. `audio_files` and `chart_files` use the same `id` as their PK and FK.
  - `audio_files` → `song` → `song_artists` / `song_genres`
  - `chart_files` → `spectrogram` → `stft` | `q_transform`
  - `chart_files` → `tempogram` / `chromagram` (each references a `spectrogram`)
- **Jobs:** `processing_jobs` (the queue; `parameters JSONB`; `error_code` FK → `error_codes`).
- **Presets:** `analysis_profiles` (`job_type` + `parameters JSONB`).
- **Naming gotcha:** `files.path` holds the generated on-disk name. `files.filename` holds the user's original name.

---

## 5. Decision log

Status: **Active**, **Superseded** (replaced; kept for history) or **Proposed** (not decided yet).

### Architecture

| # | Decision | Why | Status |
|---|---|---|---|
| A1 | The server and worker communicate **only through the DB** (`processing_jobs` is the queue). | Fewer moving parts than Redis/RabbitMQ; the job state is easy to inspect with SQL. | Active |
| A2 | Jobs are claimed with `FOR UPDATE SKIP LOCKED`. | Lets several workers run without claiming the same job. | Active |
| A3 | Job types are dispatched through a **dict** (`HANDLERS`). | The key comes from data (`job_type`), so a dict avoids an if/elif chain and adding a type means adding one entry. | Active |
| A4 | **No caching** of decoded audio or spectrograms. Every job recomputes from the uploaded file. | Cached arrays take too much space, and downsampling them loses accuracy. | Active |
| A5 | **Analysis parameters and display parameters are separate.** The `spectrogram`/`stft` tables store analysis only. Scaling and `vmin`/`vmax` are display settings. | The same analysis can be displayed many ways. Keeps the DB tables describing *what was computed*. | Active |
| A6 | `analysis_profiles.parameters` shape might be `{"analysis": {...}, "display": {...}}`. | Follows from A5. | Proposed |

### Server

| # | Decision | Why | Status |
|---|---|---|---|
| S1 | Model functions **never throw**. They return `[result, outcome]`. | Routes handle every case explicitly with a `switch`. | Active |
| S2 | Routes retry on `outcome === "connection"` up to 10 times with a linear backoff (`200ms × retry`). | Survives short DB outages. | Active |
| S3 | Multi-statement writes use a transaction (`BEGIN/COMMIT/ROLLBACK`, `release()` in `finally`). | Prevents half-written data, e.g. a file row without its job. | Active |
| S4 | Only the **SHA-256 hash** of the session token is stored. | A DB leak doesn't expose usable tokens. | Active |
| S5 | Passwords are hashed with argon2. | A modern, deliberately slow password hash. | Active |
| S6 | The server should **validate job parameters before enqueuing**. | Reject bad input early instead of failing in the worker. | Proposed (route not written) |

### Worker: errors

| # | Decision | Why | Status |
|---|---|---|---|
| E1 | Errors are **custom exception classes** with a class attribute `code`, all subclasses of `JobError`. | The handler catches one base class, and each subclass carries its own DB code. | Active |
| E2 | Handlers do `except JobError as e` → `e.code`, then `except Exception` → code 1. | Errors we expected get specific codes; anything else gets the generic code. | Active (not wired yet) |
| E3 | **Don't** map built-in `ValueError`/`TypeError` to codes. | librosa and numpy raise them too, so they don't tell you which validation failed. | Active |
| E4 | Every `code` needs a row in `error_codes` in seed.sql. | `processing_jobs.error_code` is an FK, so a missing row makes the failure UPDATE itself fail. | Active |
| E5 | Import exception classes **directly** (`from error import X`), not through a string-keyed dict. | A typo fails at import time instead of turning into a `KeyError` at runtime. Rule: use a dict when the key comes from data, a name when you know it in advance. | Active (2026-12-07) |
| E6 | Exceptions carry a **message** that includes the bad value (type errors give the type name). | The code says *what kind* of error, the message says *which parameter and what value*. | Active (2026-12-07) |
| E7 | Only messages from `JobError` are meant to be shown to users. | Library messages can leak paths or internals. | Active (2026-12-07) |
| E8 | `NullParameterError` (code 4) is kept for future required parameters, although nothing raises it now. | Planned use. Review it during cleanup. | Active (2026-12-07) |

Current codes: 1 `JobError`, 2 `InvalidParameterValueError`, 3 `InvalidParameterTypeError`, 4 `NullParameterError`.

### Worker: parameters and scaling

| # | Decision | Why | Status |
|---|---|---|---|
| P1 | Read job params with `.get(key, default)`. JSONB arrives as a dict (no `json.loads`). Write JSON back with `Jsonb(...)`. | psycopg 3 behavior. | Active |
| P2 | Validate type **and** range for every user parameter. Reject `bool` explicitly. | `bool` is a subclass of `int`, so `True` would pass as `1`. | Active |
| P3 | A **missing or `null`** parameter falls back to a **default**. It is not an error. | Optional parameters stay optional. `null` is treated the same as a missing key. | **Superseded by P13** (2026-12-07) |
| P4 | Accept any value that **works**, even if the result is useless. Only reject values that **break** something. | The user chooses; the app doesn't judge usefulness. | Active (2026-12-07) |
| P5 | Scaling functions are **plain stateless functions**, not a class. | Scaling is a transformation with no state to hold. | Active |
| P6 | All scaling functions share the signature **`(S, params)`**. Unused params are named `_params`. | The dispatch dict calls every method the same way. | Active (2026-12-07) |
| P7 | Scaling functions return **new arrays** and never modify `S` in place. | Prevents hidden side effects. | **Superseded by P15** (2026-12-07) |
| P8 | Scaling methods are **alternatives, not chained steps**: linear, power `S^p`, dB (`amplitude_to_db`, never `power_to_db` on magnitude), log `log(1+γS)`. | Each one is a complete mapping from magnitude to displayed value. | Active |
| P9 | Power `p` range is **0 ≤ p ≤ 3**, default **2**. `p = 0` is allowed on purpose (gives a uniform image); `p < 0` is rejected (`0^-p` → inf). Use named constants (`MIN_POWER`/`MAX_POWER`/`DEFAULT_POWER`). | Follows P4. Large `p` can overflow float32. | Active (2026-12-07). Constants done (2026-12-08). |
| P10 | `vmin`/`vmax` are always user parameters, and their validation and defaults depend on the scaling method. | Their meaning changes with scaling (dB vs linear). | Active |
| P11 | **STFT only** for now (linear frequency axis). CQT, chroma and tempogram come later. | Keeps the scope small. | Active |
| P12 | STFT defaults: 50 ms frame, hop = frame/4, `hann` window. | Musically reasonable time/frequency trade-off. | Active (but see T1) |
| P13 | **A missing key always means "use the default." What `null` means is decided per parameter** (see the table below). It is not one global rule. | Some parameters give `null` a real meaning (`top_db: null` = no clipping in librosa). The **UI** explains the meaning of `null` for each parameter. | Active (2026-12-07). Replaces P3. |
| P14 | `ref` accepts **any number, including 0 and negative values**. librosa uses `abs(ref)`, so `-1` behaves like `1`. A `ref` of 0 is raised to `amin`, so values are measured against `amin` and come out large and positive. | Follows P4: it works, so it's allowed. The **UI** explains these effects. | Active (2026-12-07) |
| P15 | Scaling functions **never modify `S` in place**. They **may return `S` itself** when no transformation is needed (`linear`). | Copying would only cost memory. Code after scaling must therefore not modify the scaled array in place either, because that would change `S`. | Active (2026-12-07). Replaces P7. |
| P16 | For parameters whose effects aren't obvious (`null` meanings, `ref` ≤ 0, `p = 0`), the **worker stays permissive and the UI is responsible for explaining**. | Keeps the worker simple and leaves the choice to the user (P4). | Active (2026-12-07) |
| P17 | **Normalization is a separate step that runs before scaling.** The default is peak normalization (`"max"`), and the user can turn it off (how they opt out isn't decided yet). Defaults are starting points: they don't have to suit every normalization method, and the UI tells the user what each default is. | Keeps scaling functions single-purpose. The user decides (P4). | Active (2026-12-08) |
| P18 | Log `gamma` range is **0 ≤ γ ≤ 1e6**, default **100**, as `MIN_GAMMA`/`MAX_GAMMA`/`DEFAULT_GAMMA`. `γ < 0` is rejected because `1 + γS` can drop to ≤ 0 (NaN/-inf). `γ = 0` returns zeros early, for speed. | Follows P4 and P9. | Active (2026-12-08) |

#### Scaling parameter reference (current behavior of `scaling.py`)

Keep this table in sync with the code. The UI and server validation (S6) depend on it.

| Method | Param | Type | Valid range | Missing key | `null` |
|---|---|---|---|---|---|
| `linear` | (none) | | | | |
| `power` | `power` | int/float (not bool) | 0 ≤ p ≤ 3 | default `2` | default `2` |
| `decibel` | `ref` | int/float (not bool) | any number (see P14) | `max(S)` (loudest bin = 0 dB) | default `max(S)` |
| `decibel` | `amin` | int/float (not bool) | > 0 | `1e-5` | **type error** |
| `decibel` | `top_db` | int/float (not bool) | ≥ 0 | `80` | **no clipping** |
| `log` | `gamma` | int/float (not bool) | 0 ≤ γ ≤ 1e6 | default `100` | default `100` |

Normalization (`normalize(S, method)`, runs before scaling): `method` must be a string (otherwise a type error) and one of `"max"`, `"min-max"`, `"l1"`, `"l2"` (otherwise a value error). If the denominator is 0, it returns `S` unchanged (zeros for `min-max`).

---

## 6. Known contradictions and tensions

These are places where the current code or schema conflicts with a decision or with other code. Resolve each one deliberately.

| # | Tension | Where |
|---|---|---|
| T1 | **Defaults are defined in three places that disagree.** The schema says `spectrogram.hop_length DEFAULT 512` and `stft.n_fft DEFAULT 2048`. The worker uses a 50 ms frame and hop = frame/4, which depends on the sample rate. Which one is the source of truth? | `schema.sql`, `audio.py` |
| T2 | **The `sample_rate` param doesn't resample.** `generate_spectrogram` loads audio at its native rate (`sr=None`) but uses the `sr` param to compute `frame_len`. If a user passes `sample_rate`, the frame size is computed for a different rate than the actual audio. | `audio.py` |
| T3 | **`n_fft` is always equal to `frame_len`**, but the `stft` table stores both `n_fft` and `frame_length` as if they could differ. | `audio.py`, `schema.sql` |
| T4 | **"No caching" (A4) is only partly done.** `audio.py` still requires `CACHE_DIR` at import and defines `save_audio`. | `audio.py` |
| T5 | **Handlers store `str(e)` for every exception** in `error_message`, including library messages, and never set `error_code`. This conflicts with E2 and E7. `worker.py`'s unknown-job-type branch also sets no code. | `handlers.py`, `worker.py` |
| T6 | **`genres.name` is globally `UNIQUE`, but genres belong to a user.** Two users can't both have a "Rock" genre. A per-user rule would be `UNIQUE (user_id, name)`. | `schema.sql` |
| T7 | **`docs/schema.md` has drifted**: it's missing the `error_codes` table, `processing_jobs.error_code` and `parameters`, and `genres.user_id`, and it shows a `song.user_id` that the schema doesn't have. | `docs/schema.md` |
| T8 | `spect_gen` never sets `status='done'` or commits on success, so the transaction stays open. | `handlers.py` |

---

## 7. Open questions (undecided)

- Where should parameter **defaults** live: server, worker, or presets? See T1. P3 currently puts them in the worker.
- Do the scaling **constants** go at the top of `scaling.py` or in a shared config?
- What is the **message** for a scaling method name that isn't in the dispatch dict, and which error code does it use?
- Is `audit_log` used, and by what?
- Output **image format and storage**: where do rendered charts go on disk, and what does `files.path` hold for them?

---

## 8. Glossary

- **STFT:** short-time Fourier transform. Slices the audio into overlapping frames and FFTs each one. Gives a complex matrix of frequency × time.
- **Magnitude `S`:** `abs(stft)`, the strength of each frequency bin.
- **Frame length / `n_fft`:** samples per FFT. Longer frames give finer frequency resolution and coarser time resolution.
- **Hop length:** samples between frame starts. Smaller hops give more time columns.
- **Dispatch dict:** a dict mapping a string (from data) to a function.
- **Table-per-subtype:** each subtype table shares its PK with the parent table and adds its own columns.
