---
id: https://agentic-knowledge-base.dev/id/chunk/3d9113b2-8711-4452-9a90-6f0074021774
type: decision
level: concrete
title_ko: 규범 문서 규약 — 설계 공간 파일은 후보 링크와 양립 제약을 담는다
title: Normative-document conventions — The -space file holds candidate links and compatibility constraints
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-11-28T22:52:00+09:00}
layer: methodology
part_of: https://agentic-knowledge-base.dev/id/composite/77fa385a-9aa6-406f-b72f-bb966f6c42f8
---
**규약** — `p9-design-space-file`의 결론을 규범 문서에 싣는 문장이다.

규약: `-space` 파일에는 **변수**와 **후보**, **제약**을 쓴다. 변수는 링크가 필요한 항목이고, 후보는 도착점 집합이며, 제약은 양립 조건이다. 추상 수준에서는 변수까지, 논리 수준에서는 후보와 제약까지 채운 상태다.

규약: 열린 공간은 공간의 `generated.at`과 마지막 검토일 가운데 늦은 날부터 30일이 지나면 orchestrator가 묶어 question으로 올리고, 유저는 공간마다 후보 하나로 닫을지 열어 둘지 고른다. 상태 어휘와 공간 파일은 바꾸지 않는다(Q210-a, Q223-a). 마지막 검토일은 그 공간의 slug를 백틱으로 감싼 질문 제목(`## Q<번호>. `)을 가진 닫힌 질문지 가운데 가장 늦은 것의 `created`다. 대상은 저장소 루트에서 아래 명령으로 고른다. 명령은 측정 입력으로 닫힌 질문지 보관함을 읽는다.

```bash
for f in $(grep -l '^status: open$' space/*-space.md);
do s=$(basename $f -space.md); g=$(sed -n 's/^generated: {.*at: \([0-9-]*\)T.*/\1/p' $f); r=$(grep -lP "^## Q\d+\. \x60$s\x60" harness/user/archive/Q-*.md | xargs -r sed -n 's/^created: //p' | sort | tail -1); d=$(printf '%s\n' $g $r | sort | tail -1); ! [ "$d" \> "$(date -d '30 days ago' +%F)" ] && echo "$d $s"
done
```
