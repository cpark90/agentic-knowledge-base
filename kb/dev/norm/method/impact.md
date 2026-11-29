---
id: https://agentic-knowledge-base.dev/id/chunk/544c73da-ad3f-4d03-a0ac-8561fc696df1
type: norm
level: logical
title_ko: docs/method.md 절 — 영향 분석은 변경 전에 계산한다
title: docs/method.md section — impact analysis is computed before the change
status: draft
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-11-28T22:15:12+09:00}
layer: methodology
part_of: https://agentic-knowledge-base.dev/id/composite/ec6a4bb0-67a3-435c-bdab-850ae50240c4
heading: 영향 분석
depth: 2
---
`revalidate`의 `호출부` 열은 정의 항목의 `uses`를 세던 코드 호출부 파손의 상한이었다(2026-09-30). 코드 추출이 모듈 항목만
내게 되어 입력이 없어졌으므로 그 열을 지웠다(유저 답 Q191-a·Q208-a). 코드 변경의 영향은 모듈 항목 단위로 본다.

"X를 바꾸면 무엇이 영향받는가"를 **변경 전에** 계산한다 (`p12-change-impact-analysis`).

```
1. X의 IRI에서 satisfies / refines / constrains 역방향 질의 → 직접 의존 집합
2. 직접 의존 집합의 assumes 가정 중 X에 관한 것       → 무효화 후보
3. 단방향 규칙으로 하위 plane까지 반복
4. 결과: 청크 수 · plane 분포 · suspect가 될 링크 수 · 유저 승인이 필요한 결정 수
```

이 계산은 새 질의를 만들지 않고, 이미 있는 역방향 질의와 단방향 규칙을 조합한다. 구조 근사는
`bazel run //tools:impact -- <타깃>`이 링크를 deps로 대응시켜 `rdeps`로 낸다. 이 도구는 네 수치 가운데 항목 수와
지식 종류 분포, 승인이 필요한 결정 수의 셋과 직접 의존자 수를 낸다 (2026-09-11). 결과가 네 수치로 나오므로 변경의
크기를 비교할 수 있다. 다만 유저 승인이 필요한 수가 0이 아니면 그 변경은 자율 진행 범위를 벗어난다.
