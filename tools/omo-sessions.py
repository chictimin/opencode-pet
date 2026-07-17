#!/usr/bin/env python3
"""
opencode.db → 워커 JSON 배열 (stdin 없음, stdout 로 출력).

전역 opencode.db 의 session 테이블을 읽어 워커 목록을 뽑는다.
네이티브 의존성 없음 (python3 표준 sqlite3, macOS 기본 탑재).

usage: python3 omo-sessions.py <db_path> [directory_filter]
  directory_filter 주면 해당 프로젝트 세션만 (project 모드).

출력: [{ name, session, parent, dir, state, updatedAt }]
  updatedAt = 세션의 마지막 활동 시각(ms) = max(part.time_updated, session.time_updated).
  state 는 'working' 고정 — 활성/비활성 판정은 앱의 최근성(activeWindowMs)이 담당.
  time_archived 인 세션은 제외.
"""
import sqlite3, json, sys

def main():
    if len(sys.argv) < 2:
        print("[]"); return
    db = sys.argv[1]
    dir_filter = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else None
    # mode=ro 만 사용. immutable=1 은 WAL(-wal)을 무시해 라이브 쓰기를 못 봐서 절대 금지.
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    except Exception:
        print("[]"); return

    # 세션별 마지막 활동 시각 (part 테이블이 실제 작업 하트비트)
    last_part = {}
    try:
        for sid, mx in con.execute("SELECT session_id, MAX(time_updated) FROM part GROUP BY session_id"):
            last_part[sid] = mx
    except Exception:
        pass

    out = []
    for row in con.execute(
        "SELECT id, agent, parent_id, directory, time_updated, time_archived FROM session"
    ):
        sid, agent, parent, directory, tu, archived = row
        if archived:
            continue
        if dir_filter and directory != dir_filter:
            continue
        updated = max([x for x in (last_part.get(sid), tu) if x] or [tu or 0])
        out.append({
            "name": agent, "session": sid, "parent": parent,
            "dir": directory, "state": "working", "updatedAt": updated,
        })
    print(json.dumps(out))

if __name__ == "__main__":
    main()
