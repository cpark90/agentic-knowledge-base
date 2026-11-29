---
id: https://agentic-knowledge-base.dev/id/chunk/166b54ec-3988-4fa3-87c4-8ab006ed9a08
type: requirement
level: functional
pattern: ubiquitous
title_ko: 최소 단위는 42의 배수 토큰 상한의 자립 단위 지식이다
former_title_ko: ["최소 단위는 42의 배수 토큰 상한의 자립 청크다", "최소 단위는 42의 배수 토큰 상한의 자립 지식 항목이다"]
title: The minimal unit is a self-contained chunk bounded by a multiple of 42 tokens
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}, {resource: https://agentic-knowledge-base.dev/id/doc-structure}]
assumes: [https://agentic-knowledge-base.dev/id/asm-tokenizer-lock-holds, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-10-25T13:47:12+09:00}
part_of: https://agentic-knowledge-base.dev/id/comp-req-agent
---
**요구** — 체계는 지식의 최소 단위를 본문이 **토큰 상한**(42의 배수 — 저작 산문 1,092, 인용 2,856; 고정된 계수기로 센다) 이하인 한 주제의 자립적 단위 지식으로 유지하여야 한다 — 5,418토큰 컨텍스트에 4~5개가 조망되도록(유저 정정 2026-10-01: 단위는 줄이 아니라 토큰).

- **이해관계자**: 에이전트 · **관심사**: 좁은 관측
- **출처**: 노트 1.1절·1.4절·4.1절

조망 단위가 정해져 있어야 무엇이 들어오고 무엇이 빠졌는지 셀 수 있다.
