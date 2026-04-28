import sqlite3
from pathlib import Path

DB_PATH = Path("data/tracker.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


ROADMAP_SEED = [
    # phase, sort, week_label, title, description, tags, status
    (1, 1, "Нед. 1–2",  "Linux — файловая система и права",   "Иерархия директорий, права доступа, пользователи, процессы, systemd.", "", "done"),
    (1, 2, "Нед. 3–5",  "Bash scripting",                      "Циклы, функции, параметры, проверки файлов, сравнения. Скрипты для автоматизации рутины.", "", "done"),
    (1, 3, "Нед. 6–7",  "Сети и протоколы",                    "TCP/IP, DNS, HTTP/HTTPS, OSI-модель. Как данные путешествуют по сети.", "", "done"),
    (1, 4, "Нед. 8",    "Сокеты + Prometheus/Grafana (база)",  "Сокеты как механизм коммуникации. Первый дашборд в Grafana.", "", "done"),
    (2, 1, "Нед. 9–10", "SQL Basics (B1–B3)",                  "SELECT, JOIN, UNION, CTE, WHERE, ORDER BY, CASE. Базовые операции — фундамент всего остального.", "School 21", "done"),
    (2, 2, "Нед. 11–12","DML + Snapshots (B4–B5)",             "INSERT, UPDATE, DELETE, SET-операции. VIEW и MATERIALIZED VIEW — когда и зачем.", "School 21", "done"),
    (2, 3, "Нед. 13",   "Рекурсивный CTE + Графы (B6)",       "Salesman problem, обход графов, рекурсия в SQL. Потом любой граф будешь читать в уме.", "School 21 B6", "current"),
    (2, 4, "Нед. 14",   "Индексы + EXPLAIN (B7)",              "B-tree, Hash, GIN, GiST. Как читать план запроса — ключевой DevOps-навык для дежурства.", "School 21", "upcoming"),
    (2, 5, "Нед. 15–16","Window Functions + OLAP (B9)",        "ROW_NUMBER, RANK, LAG/LEAD, скользящие окна. Мощный инструмент аналитических запросов.", "Параллельно B8", "upcoming"),
    (2, 6, "Нед. 17–18","Транзакции + MVCC (B10)",             "Isolation levels, deadlocks, MVCC под капотом PostgreSQL. Без этого нельзя дежурить на prod-базах.", "", "upcoming"),
    (2, 7, "Нед. 19–20","PL/pgSQL + DWH (B11–B12)",           "Хранимые процедуры, триггеры. Star schema, Data Warehouse — основа аналитических систем.", "", "upcoming"),
    (3, 1, "Нед. 21–22","Docker основы",                       "Образы, контейнеры, слои, volumes, networks. Dockerfile — лучшие практики. Multi-stage builds.", "", "upcoming"),
    (3, 2, "Нед. 23–24","Docker Compose",                      "Multi-container приложения, depends_on, env-файлы, healthchecks. Postgres + app в одной сети.", "", "upcoming"),
    (3, 3, "Нед. 25–28","GitHub Actions CI/CD",                "Автоматический билд, тесты, деплой. Настройка пайплайна с нуля для реального проекта.", "Jenkins параллельно", "upcoming"),
    (4, 1, "Нед. 29–32","Kubernetes основы",                   "Pod, Deployment, Service, Namespace, ConfigMap, Secrets. kubectl как основной инструмент дежурного.", "", "upcoming"),
    (4, 2, "Нед. 33–36","Helm + Ingress + Storage",            "Пакетный менеджер Kubernetes. PersistentVolume, Ingress-контроллер, RBAC-основы.", "", "upcoming"),
    (4, 3, "Нед. 37–40","Prometheus + Grafana (боевой режим)", "Метрики приложений, alerting rules, дашборды для дежурства. Не демо — реальный alerting.", "", "upcoming"),
    (5, 1, "Нед. 41–44","Python для DevOps",                   "Автоматизация задач, работа с API, скрипты для мониторинга и деплоя. Boto3 / paramiko / fabric.", "", "upcoming"),
    (5, 2, "Нед. 45–48","Cloud основы (AWS или GCP)",          "EC2, S3, IAM, VPC, RDS. Terraform для инфраструктуры как кода. Первый реальный деплой в облако.", "выбрать один провайдер", "upcoming"),
    (5, 3, "Нед. 49–52","Резюме + Портфолио + Собесы",         "3–5 проектов в GitHub, оформленное резюме, подготовка к техническим вопросам. Первые реальные собесы.", "", "upcoming"),
]


def _seed_roadmap(conn):
    count = conn.execute("SELECT COUNT(*) as c FROM roadmap_topics").fetchone()["c"]
    if count > 0:
        return
    conn.executemany(
        "INSERT INTO roadmap_topics (phase, sort_order, week_label, title, description, tags, status) VALUES (?,?,?,?,?,?,?)",
        ROADMAP_SEED,
    )


def init_db():
    DB_PATH.parent.mkdir(exist_ok=True)
    with get_connection() as conn:
        conn.executescript("""
            PRAGMA foreign_keys = ON;
        """)
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS moods (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                score INTEGER NOT NULL,
                comment TEXT,
                created_at TEXT DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                title TEXT NOT NULL,
                done INTEGER DEFAULT 0,
                priority INTEGER DEFAULT 2,
                time_slot TEXT,
                carried_over INTEGER DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                emoji TEXT DEFAULT '📋',
                created_at TEXT DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS template_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                template_id INTEGER NOT NULL REFERENCES templates(id) ON DELETE CASCADE,
                title TEXT NOT NULL,
                time_slot TEXT,
                priority INTEGER DEFAULT 2
            );
            CREATE TABLE IF NOT EXISTS habits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                emoji TEXT DEFAULT '✓',
                created_at TEXT DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS habit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
                date TEXT NOT NULL,
                done INTEGER DEFAULT 1,
                UNIQUE(habit_id, date)
            );
            CREATE TABLE IF NOT EXISTS day_summary (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL UNIQUE,
                done_text TEXT,
                unclear_text TEXT,
                tomorrow_text TEXT,
                sleep_time TEXT,
                updated_at TEXT DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS roadmap_topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                phase INTEGER NOT NULL,
                sort_order INTEGER NOT NULL,
                week_label TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                tags TEXT,
                status TEXT DEFAULT 'upcoming',
                note TEXT
            );
            CREATE TABLE IF NOT EXISTS roadmap_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic_id INTEGER REFERENCES roadmap_topics(id),
                event_type TEXT NOT NULL,
                description TEXT,
                created_at TEXT DEFAULT (datetime('now'))
            );
        """)
        _seed_roadmap(conn)
