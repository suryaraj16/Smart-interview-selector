#!/usr/bin/env python3
"""
smart_interview_simple_nocsv.py
Very simple Smart Interview Selector (no CSV). Uses only JSON for storage.
Run: python smart_interview_simple_nocsv.py
"""

import os
import json
import random
import datetime

DATA_DIR = "sis_simple_nocsv_data"
QUESTIONS_FILE = os.path.join(DATA_DIR, "questions.json")
PROGRESS_FILE = os.path.join(DATA_DIR, "progress.json")
LAST_SESSION = os.path.join(DATA_DIR, "last_session.json")


# ---------- helpers ----------
def ensure_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def today_iso():
    return datetime.date.today().isoformat()


def add_days(iso_date, days):
    d = datetime.date.fromisoformat(iso_date)
    return (d + datetime.timedelta(days=days)).isoformat()


# ---------- seed questions ----------
def seed_questions():
    return [
        {"id": 1, "question": "Explain TCP vs UDP.", "topic": "Networking",
         "difficulty": "medium", "tags": ["tcp","udp"], "est": 3},
        {"id": 2, "question": "Reverse a linked list (in-place).", "topic": "DS",
         "difficulty": "medium", "tags": ["linked-list"], "est": 8},
        {"id": 3, "question": "What is normalization (1NF,2NF,3NF)?", "topic": "DB",
         "difficulty": "easy", "tags": ["sql"], "est": 5},
    ]


# ---------- state ----------
def load_state():
    ensure_dir()
    qs = load_json(QUESTIONS_FILE, None)
    if qs is None:
        qs = seed_questions()
        save_json(QUESTIONS_FILE, qs)
    prog = load_json(PROGRESS_FILE, {})
    return qs, prog


def save_state(qs, prog):
    ensure_dir()
    save_json(QUESTIONS_FILE, qs)
    save_json(PROGRESS_FILE, prog)


def next_id(questions):
    if not questions:
        return 1
    return max(q["id"] for q in questions) + 1


def print_q(q):
    print(f"[{q['id']}] ({q['topic']}/{q['difficulty']}) est:{q.get('est','?')}m - {q['question']}")


# ---------- simple priority ----------
def priority(q, prog):
    base = 1.0
    if q.get("difficulty") == "hard":
        base *= 1.4
    elif q.get("difficulty") == "easy":
        base *= 0.8

    pid = str(q["id"])
    p = prog.get(pid, {})
    avg = p.get("avg", 0.5)
    last = p.get("last_review")
    days = 999
    if last:
        days = (datetime.date.today() - datetime.date.fromisoformat(last)).days
    base *= (1 + min(days / 30.0, 2.0))
    base *= (1 + (1 - avg))
    return base


def filter_questions(questions, topics=None, difficulties=None):
    out = []
    for q in questions:
        if topics and q["topic"] not in topics:
            continue
        if difficulties and q["difficulty"] not in difficulties:
            continue
        out.append(q)
    return out


def generate_session(questions, prog, n=5, topics=None, diffs=None, time_budget=None):
    pool = filter_questions(questions, topics, diffs)
    if not pool:
        return []
    weights = [priority(q, prog) for q in pool]
    total = sum(weights)
    if total > 0:
        weights = [w / total for w in weights]
    else:
        weights = None

    selected = []
    remaining = time_budget if time_budget else 10**9
    tries = 0
    while len(selected) < n and tries < n * 6 and pool:
        q = random.choices(pool, weights=weights, k=1)[0] if weights else random.choice(pool)
        if q in selected:
            tries += 1
            continue
        if q.get("est") and q["est"] > remaining:
            pool = [x for x in pool if x != q]
            if weights:
                weights = [priority(x, prog) for x in pool]
                s = sum(weights)
                weights = [w / s for w in weights] if s else None
            tries += 1
            continue
        selected.append(q)
        remaining -= q.get("est", 0)
        tries += 1
    return selected


# ---------- runner ----------
def run_interview(session, prog):
    if not session:
        print("No questions to run.")
        return
    print("\n--- Starting Interview ---")
    for q in session:
        print("\n-------------------------")
        print_q(q)
        input("Press Enter when you finish answering (use a timer if you want)...")
        while True:
            s = input("Rate yourself 0-10 (10=perfect): ").strip()
            try:
                s = float(s)
                if 0 <= s <= 10:
                    break
            except:
                pass
            print("Enter a number 0-10.")
        norm = s / 10.0
        pid = str(q["id"])
        entry = prog.get(pid, {"n": 0, "avg": 0.0})
        n = entry["n"]
        avg = entry["avg"]
        new_n = n + 1
        new_avg = (avg * n + norm) / new_n
        if norm >= 0.8:
            days = 7
        elif norm >= 0.5:
            days = 3
        else:
            days = 1
        prog[pid] = {
            "n": new_n,
            "avg": new_avg,
            "last_review": today_iso(),
            "next_review": add_days(today_iso(), days)
        }
        print(f"Saved. avg={new_avg:.2f}, next_review={prog[pid]['next_review']}")
    save_json(PROGRESS_FILE, prog)
    print("\n--- Interview finished ---")


# ---------- due ----------
def view_due(questions, prog):
    today = today_iso()
    due = []
    for q in questions:
        pid = str(q["id"])
        p = prog.get(pid, {})
        nxt = p.get("next_review")
        if not nxt or datetime.date.fromisoformat(nxt) <= datetime.date.fromisoformat(today):
            due.append(q)
    if not due:
        print("No due questions. Great!")
    else:
        print(f"{len(due)} due questions:")
        for q in due:
            print_q(q)


# ---------- CLI ----------
def main():
    questions, prog = load_state()
    while True:
        print("\n=== Smart Interview (very simple) ===")
        print("1) List questions")
        print("2) Add question")
        print("3) Remove question")
        print("4) Generate session")
        print("5) Run last session")
        print("6) View due questions")
        print("7) Save & Exit")
        choice = input("Choose: ").strip()
        if choice == "1":
            topic = input("Filter by topic (blank=all): ").strip()
            for q in (questions if not topic else [x for x in questions if x["topic"].lower()==topic.lower()]):
                print_q(q)
        elif choice == "2":
            text = input("Question text: ").strip()
            if not text:
                print("Cancelled"); continue
            topic = input("Topic (e.g., DS, Networking): ").strip() or "General"
            diff = input("Difficulty (easy/medium/hard): ").strip().lower() or "medium"
            tags = input("Tags (comma separated, optional): ").strip()
            tags_list = [t.strip() for t in tags.split(",")] if tags else []
            est = input("Estimated minutes (default 5): ").strip()
            try:
                est = int(est) if est else 5
            except:
                est = 5
            qid = next_id(questions)
            questions.append({"id": qid, "question": text, "topic": topic, "difficulty": diff, "tags": tags_list, "est": est})
            print("Added id", qid)
        elif choice == "3":
            for q in questions:
                print_q(q)
            rid = input("Enter id to remove: ").strip()
            try:
                rid = int(rid)
            except:
                print("Invalid"); continue
            before = len(questions)
            questions = [q for q in questions if q["id"] != rid]
            if len(questions) < before:
                print("Removed", rid)
            else:
                print("Not found")
        elif choice == "4":
            n = input("How many questions (default 5): ").strip()
            try: n = int(n) if n else 5
            except: n = 5
            topics = input("Topics (comma sep, blank=all): ").strip()
            topics_list = [t.strip() for t in topics.split(",")] if topics else None
            diffs = input("Difficulties (comma sep, blank=all): ").strip()
            diffs_list = [d.strip() for d in diffs.split(",")] if diffs else None
            tb = input("Time budget minutes (blank=no limit): ").strip()
            try: tb = int(tb) if tb else None
            except: tb = None
            session = generate_session(questions, prog, n, topics_list, diffs_list, tb)
            if not session:
                print("No matching questions")
            else:
                print("Generated session:")
                for q in session:
                    print_q(q)
                save_json(LAST_SESSION, session)
                print("Saved to last_session.json")
        elif choice == "5":
            if not os.path.exists(LAST_SESSION):
                print("No session found. Generate one first.")
            else:
                session = load_json(LAST_SESSION, [])
                run_interview(session, prog)
        elif choice == "6":
            view_due(questions, prog)
        elif choice == "7":
            save_state(questions, prog)
            print("Saved. Bye.")
            break
        else:
            print("Unknown option.")


if __name__ == "__main__":
    main()
