#!/usr/bin/env python3
"""geo_insights.json → index.html 정적 섹션 동기화.

배경: 이 저장소는 빌드 파이프라인 없이 정적 파일을 그대로 GitHub Pages로 배포합니다.
`geo_insights.json`(주간 GEO 콘텐츠 원본)이 index.html·app.js 어디에서도 참조되지 않아
만들어만 두고 배포되지 않던 상태였습니다. 이 스크립트는 그 JSON을 단일 출처로
index.html의 GEO_INSIGHT 마커 구간에 정적 HTML을 다시 써 넣습니다.

JS 미실행 크롤러(AI 검색)도 내용을 읽을 수 있도록 런타임 fetch 대신 정적 주입을 택했습니다.
JSON을 갱신한 뒤 아래를 실행하면 화면·HTML이 함께 바뀝니다.

    python3 scripts/sync_geo_insight.py

마커가 없으면(처음 실행) 아무 것도 하지 않으니, 새 섹션을 만들 때는 index.html에
    <!-- GEO_INSIGHT:START --> … <!-- GEO_INSIGHT:END -->
를 먼저 넣어 주세요.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JSON_PATH = ROOT / "geo_insights.json"
HTML_PATH = ROOT / "index.html"
START = "<!-- GEO_INSIGHT:START -->"
END = "<!-- GEO_INSIGHT:END -->"


def inline(text: str) -> str:
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"`([^`]+)`", r'<code style="padding:1px 5px; border-radius:4px; background:#f1f5f9; font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:0.95em;">\1</code>', text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^\s)]+)\)", r'<a href="\2">\1</a>', text)
    return text


def render_markdown(md: str) -> str:
    out: list[str] = []
    lines = md.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue
        if stripped == "---":
            out.append('<hr style="margin:28px 0; border:0; border-top:1px solid #e2e8f0;" />')
            i += 1
            continue

        # 표
        if stripped.startswith("|") and stripped.endswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            header = rows[0]
            body = [r for r in rows[1:] if not all(re.fullmatch(r":?-{2,}:?", c or "") for c in r)]
            thead = "".join(f'<th style="padding:10px 12px; text-align:left; border:1px solid #e2e8f0; background:#f8fafc;">{inline(c)}</th>' for c in header)
            tbody = "".join(
                "<tr>" + "".join(f'<td style="padding:10px 12px; border:1px solid #e2e8f0; color:#334155;">{inline(c)}</td>' for c in r) + "</tr>"
                for r in body
            )
            out.append(
                '<div style="overflow-x:auto; margin:16px 0;"><table style="width:100%; border-collapse:collapse; font-size:14.5px; border:1px solid #e2e8f0;">'
                f"<thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table></div>"
            )
            continue

        if stripped.startswith("### "):
            out.append(f'<h3 style="margin:22px 0 8px; font-size:18px; font-weight:800; color:#0f172a;">{inline(stripped[4:])}</h3>')
            i += 1
            continue
        if stripped.startswith("## "):
            out.append(f'<h3 style="margin:22px 0 8px; font-size:20px; font-weight:900; color:#0f172a;">{inline(stripped[3:])}</h3>')
            i += 1
            continue
        if stripped.startswith("> "):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append(
                '<blockquote style="margin:14px 0; padding:14px 18px; background:#f0fdfa; border-left:4px solid #0d9488; border-radius:0 8px 8px 0; color:#134e4a; line-height:1.8;">'
                + inline(" ".join(buf))
                + "</blockquote>"
            )
            continue
        if stripped.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(lines[i].strip()[2:])
                i += 1
            out.append(
                '<ul style="margin:12px 0 12px 20px; padding-left:6px; line-height:1.85; color:#334155;">'
                + "".join(f"<li>{inline(it)}</li>" for it in items)
                + "</ul>"
            )
            continue

        out.append(f'<p style="margin:10px 0; line-height:1.85; color:#334155;">{inline(stripped)}</p>')
        i += 1

    return "\n        ".join(out)


def main() -> int:
    if not JSON_PATH.exists():
        print("geo_insights.json이 없습니다.", file=sys.stderr)
        return 1
    data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    page = HTML_PATH.read_text(encoding="utf-8")

    if START not in page or END not in page:
        print("index.html에 GEO_INSIGHT 마커가 없어 동기화를 건너뜁니다.", file=sys.stderr)
        return 1

    title = html.escape(data.get("section_title", ""), quote=False)
    updated = html.escape(data.get("updated_at", ""), quote=False)
    body = render_markdown(data.get("content_markdown", ""))

    section = f"""{START}
  <section id="clinical-insight" aria-labelledby="clinical-insight-title" style="padding:56px 20px; background:#f8fafc;">
    <div style="max-width:960px; margin:0 auto;">
      <span style="display:inline-block; padding:4px 12px; border-radius:9999px; background:#e0f2fe; color:#0369a1; font-size:12px; font-weight:800;">이번 주 임상 가이드</span>
      <h2 id="clinical-insight-title" style="margin:12px 0 6px; font-size:clamp(21px,2.6vw,28px); font-weight:900; color:#0f172a; line-height:1.45;">{title}</h2>
      <p style="margin:0 0 6px; color:#64748b; font-size:13.5px;">최종 갱신 <time datetime="{updated}">{updated}</time> · 에스앤제이 동물병원 임상진료팀</p>
      <div style="margin-top:14px;">
        {body}
      </div>
    </div>
  </section>
  {END}"""

    start_idx = page.index(START)
    end_idx = page.index(END) + len(END)
    new_page = page[:start_idx] + section + page[end_idx:]
    HTML_PATH.write_text(new_page, encoding="utf-8")
    print(f"GEO 인사이트 섹션 동기화 완료 — {data.get('updated_at')} / {len(body)}자")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
