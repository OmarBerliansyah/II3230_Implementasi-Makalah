# Agent-Assisted Cryptanalysis on Toy-LWE

Penelitian ini menguji sejauh mana agen eksperimen dapat mengotomasi pemilihan konfigurasi lattice reduction (LLL/BKZ) terhadap Toy-LWE yang sengaja dibuat lemah. Repositori ini adalah testbed riset dan demo, bukan implementasi production-grade dari ML-KEM, Kyber, atau secure messaging.

## Struktur Repositori

```text
.
|-- attacker/               # Attacker agent lokal, tidak diekspos publik
|   |-- core/
|   |   |-- targets/        # TargetAdapter: local/remote Toy-LWE
|   |   |-- attacks/        # AttackBackend: brute force, LLL, BKZ
|   |   |-- policies/       # AgentPolicy: random, grid, rule-based, bandit
|   |   |-- llm/            # Optional local LLM advisor for Level 3
|   |   `-- runner/         # ExperimentRunner + evaluator
|   |-- logs/               # CSV/JSON experiment logs
|   `-- tests/              # Regression tests untuk attack core
|
`-- services/               # Microservices sisi target/demo
    |-- api-gateway/        # Nginx reverse proxy
    |-- auth-service/       # FastAPI: register, login, JWT ES256
    |-- crypto-service/     # FastAPI: Toy-LWE params, challenge, HKDF helper
    |-- message-service/    # FastAPI: ciphertext message storage
    |-- experiment-service/ # FastAPI: experiment log ingestion & dashboard API
    `-- frontend-nextjs/    # Next.js: demo chat + experiment dashboard
```

## Quick Start

```powershell
# 1. Unit tests
.\.venv\Scripts\python.exe -m pytest services\crypto-service\tests\
.\.venv\Scripts\python.exe -m pytest attacker\tests\

# 2. Local attacker sanity check
.\.venv\Scripts\python.exe attacker\run_experiment.py --policy rule_based --profile toy_weak --episodes 30 --log-dir attacker\logs

# 3. Train Level 2 AI model (LinUCB)
.\.venv\Scripts\python.exe attacker\train_bandit.py --profiles toy_weak,toy_medium --cycles 2 --episodes-per-profile 6 --model-out attacker\models\bandit_policy.json --log-dir attacker\logs

# 4. Evaluate trained model
.\.venv\Scripts\python.exe attacker\run_experiment.py --policy bandit --profile toy_medium --episodes 12 --model-in attacker\models\bandit_policy.json --log-dir attacker\logs

# 5. Optional Level 3 local LLM advice
.\.venv\Scripts\python.exe attacker\llm_advisor.py --logs-dir attacker\logs --model qwen2.5-coder:7b --output attacker\logs\llm_advice.md

# 6. Generate auth-service keypair
Push-Location services\auth-service
..\..\.venv\Scripts\python.exe -c "from app.core.security import generate_ec_keypair; generate_ec_keypair()"
Pop-Location

# 7. Jalankan semua service
docker compose up --build

# 8. Buka gateway lokal
http://localhost:8080

# 9. Expose gateway via Cloudflare Tunnel (opsional)
cloudflared tunnel --url http://localhost:8080
```

Port host menggunakan `8080` karena port `80` sering sudah dipakai service lokal lain. Di dalam Docker network, gateway tetap mendengarkan port `80`.

## One-Command MVP Workflow

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_mvp.ps1
```

Script ini menjalankan unit test, training bandit, evaluasi model terlatih, LLM advice lokal/fallback, generate keypair, dan `docker compose up --build -d`. Tunnel publik tidak dinyalakan otomatis. Untuk menyalakannya secara eksplisit:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_mvp.ps1 -StartTunnel
```

## Paper Evidence Workflow

Untuk run serius menuju tabel/plot makalah, gunakan batch evidence runner. Default berikut menjalankan `4 profile x 3 policy x 50 seed = 600` evaluation run, dengan training seed bandit yang terpisah dari evaluation seed.

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_evidence.ps1
```

Untuk run lebih kuat:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_evidence.ps1 -Seeds 100
```

Command Python langsung:

```powershell
.\.venv\Scripts\python.exe attacker\run_evidence.py --profiles toy_weak,toy_medium,toy_hard,uniform_probe --policies grid,rule_based,bandit --seeds 50 --train-seeds 30 --model-path attacker\models\bandit_policy.json --log-dir attacker\logs
```

Output utama tersimpan sebagai `attacker\logs\evidence_*runs.csv`, `attacker\logs\evidence_*runs.json`, dan `attacker\logs\evidence_*runs_summary.json`.

### Final Robustness Follow-Up

Hasil 600-run pertama sudah cukup untuk mulai menulis makalah, tetapi final run yang paling bernilai adalah generalization check. Tujuannya bukan membuat klaim bahwa AI membobol PQC, melainkan menguji apakah Level 2 bandit hanya cocok pada distribusi small-secret atau dapat membaik setelah melihat kurikulum training yang lebih beragam.

Jalankan pembanding narrow-trained bandit:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_evidence.ps1 -Seeds 50 -TrainProfiles "toy_weak,toy_medium" -ModelPath "attacker\models\bandit_policy_narrow.json"
```

Lalu jalankan mixed-trained bandit dengan seed evaluasi yang sama:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_evidence.ps1 -Seeds 50 -TrainProfiles "toy_weak,toy_medium,toy_hard,uniform_probe" -ModelPath "attacker\models\bandit_policy_mixed.json"
```

Interpretasi yang dicari:

- Jika mixed-trained bandit naik pada `uniform_probe`, klaim yang aman adalah training curriculum membantu robustness terhadap secret-distribution shift.
- Jika tetap kalah dari rule-based, klaim yang aman adalah cryptanalytic prior eksplisit masih lebih robust daripada LinUCB sederhana pada out-of-distribution Toy-LWE.
- Jika `toy_hard` tetap 100% sukses, gunakan runtime median/p95 sebagai bukti scaling cost, bukan failure-rate hardness.

### Phase-Transition Follow-Up

Untuk analisis yang lebih kuat, repo juga menyediakan profile tambahan yang mencari batas praktis serangan: `toy_harder_binary`, `toy_harder_ternary`, dan `toy_harder_uniform`.

Probe cepat:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_evidence.ps1 -ProfileSet phase_transition -Seeds 20 -TrainProfiles "toy_weak,toy_medium,toy_hard,uniform_probe" -ModelPath "attacker\models\bandit_policy_phase_probe.json"
```

Final phase-transition run:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_evidence.ps1 -ProfileSet phase_transition -Seeds 50 -TrainProfiles "toy_weak,toy_medium,toy_hard,uniform_probe" -ModelPath "attacker\models\bandit_policy_phase_final.json"
```

Script membaca hingga 1.200 record terakhir saat membuat Level 3 advice, sehingga seluruh `7 profile x 3 policy x 50 seed = 1.050` evaluation run ikut dianalisis.

Target analisanya adalah mencari pola `success 100% -> 80% -> 50% -> 10% -> 0%`, bukan memaksakan semua profile berhasil ditembus. Failure yang terukur justru penting untuk bagian batas praktis serangan.

## Difficulty Profiles

| Profile | Tujuan | Parameter default |
| --- | --- | --- |
| `toy_weak` | Sanity check dan observability | `n=8, q=97, m=16, secret=binary` |
| `toy_medium` | Training signal utama | `n=12, q=257, m=28, secret=binary` |
| `toy_hard` | Failure analysis/stress test | `n=16, q=769, m=40, secret=ternary` |
| `toy_harder_binary` | Phase-transition binary probe | `n=18, q=769, m=32, secret=binary` |
| `toy_harder_ternary` | Phase-transition ternary probe | `n=18, q=769, m=32, secret=ternary` |
| `toy_harder_uniform` | Phase-transition uniform probe | `n=10, q=257, m=24, secret=uniform` |
| `uniform_probe` | Kontras secret uniform | `n=8, q=97, m=20, secret=uniform` |

## Agent Levels

| Level | Nama | Status |
| --- | --- | --- |
| 0 | Baseline algorithm (random/grid) | Wajib |
| 1 | Rule-based agent | Wajib |
| 2 | Contextual bandit | Target MVP |
| 3 | Local LLM/RAG planner | Opsional |

Level 2 menghasilkan artefak model di `attacker\models\bandit_policy.json`. Level 3 membaca log dan memberi rekomendasi eksperimen berikutnya; ia tidak menjadi evaluator matematis dan tidak mengubah hasil attack.

## Local LLM Guidance

Default Level 3 sekarang adalah Ollama dengan `qwen2.5-coder:7b` agar output advisor lebih teknikal, terstruktur, dan cukup kuat untuk membaca log evidence yang panjang. Jika runtime atau RAM terasa berat, turunkan ke `qwen2.5-coder:3b` atau `qwen2.5-coder:1.5b`.

Fine-tuning tidak diperlukan untuk MVP karena dataset log masih kecil; kualitas lebih stabil dengan prompt terstruktur dan synthetic experiment logs yang cukup banyak.

Level 3 boleh bertindak sebagai attack-planning agent hanya di sandbox Toy-LWE: membaca log, menyarankan matrix eksperimen, dan memanggil runner yang sudah di-allowlist. Ia tidak menjalankan autonomous pentest terhadap target eksternal dan tidak menggantikan evaluator matematis.

Untuk menjaga compliance eksperimen, Level 3 hanya boleh membaca parameter publik, log eksperimen, dan summary. Ia tidak boleh membaca database internal victim service, mengubah label success/failure, menjalankan command di luar runner yang sudah ditentukan, atau melakukan scanning target eksternal. Guardrail ini selaras dengan prinsip trustworthy AI NIST AI RMF, OWASP LLM guidance tentang excessive agency, dan batas penelitian yang tidak menyerang sistem pihak ketiga.

## Batasan Akademik dan Keamanan

- Toy-LWE digunakan sebagai testbed terkendali dengan parameter lemah, terutama secret kecil/binary agar lattice reduction dapat diamati pada perangkat terbatas.
- Penelitian ini tidak menyerang ML-KEM/Kyber standar, tidak menyerang sistem pihak ketiga, dan tidak membuktikan kelemahan post-quantum cryptography produksi.
- Chat UI adalah permukaan demo. Klaim utama penelitian berada pada Toy-LWE challenge, attack backend, agent policy, evaluator, dan log eksperimen.
- Auth/message/experiment service cukup untuk demonstrasi boundary microservice, tetapi belum dimaksudkan sebagai sistem production-secure.

## Tech Stack

- Attack core: Python 3.11+, NumPy, fpylll jika tersedia
- Services: FastAPI, SQLite volume untuk dev, Docker Compose
- Frontend: Next.js 15, TypeScript, Tailwind CSS
- Gateway: Nginx
- Optional exposure: Cloudflare Tunnel
