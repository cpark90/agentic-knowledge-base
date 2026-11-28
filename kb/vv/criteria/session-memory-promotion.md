---
id: https://agentic-knowledge-base.dev/id/chunk/8f99e13b-7e9a-43f0-8dad-46f0ac143a87
type: contract
level: logical
title_ko: 승격은 작업 메모리의 관측이나 역할 메모리의 교훈을 근거로 드는 주제 지식 종류의 단위 지식이 있는지와 승격 규칙이 프로젝트 입력으로 적혔는지를 사람이 확인한다
former_title_ko: ["승격은 관측을 출처로 가리키는 주제 plane 청크가 있는지와 승격 규칙이 프로젝트 입력으로 적혔는지를 사람이 확인한다", "승격은 관측을 출처로 가리키는 주제 지식 종류의 지식 항목이 있는지와 승격 규칙이 프로젝트 입력으로 적혔는지를 사람이 확인한다", "승격은 관측을 출처로 가리키는 주제 지식 종류의 단위 지식이 있는지와 승격 규칙이 프로젝트 입력으로 적혔는지를 사람이 확인한다"]
title: Promotion is confirmed by a person checking that a topic-plane chunk rests on a working-memory observation or a role-memory lesson and that the promotion rule is written down as a project input
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: vnv/claude-opus-5-5, at: 2026-11-28T17:57:14+09:00}
verified: [{by: vnv/claude-sonnet-5-5, at: 2026-10-06T10:55:34+09:00}, {by: vnv/claude-opus-5-5, at: 2026-10-24T22:39:25+09:00}, {by: vnv/claude-opus-5-5, at: 2026-10-25T13:46:23+09:00}, {by: vnv/claude-opus-5-5, at: 2026-11-28T17:58:42+09:00}]
refines: [https://agentic-knowledge-base.dev/id/chunk/c7aaa3bd-826c-425b-9d0d-76d009002ae6]
---
**합격 기준** — 기준 종류는 **사람 확인**이다. 사람은 두 경로 중 하나 이상에서 승격 사례가 있는지와 승격 규칙(언제·무엇을)이 문서로 적혀 있는지를 본다.

- **작업 메모리 경로** — `∃ c ∈ 주제 plane: sources(c) ∋ o ∨ (c prov:wasDerivedFrom o)` 인 관측 `o ∈ memory` 가 있다.
- **역할 메모리 경로** — 결정·규범 절·요구 중 근거 서술이 역할 메모리의 교훈 `l` 을 인용하는 단위 지식 `c` 가 있고, `l` 이 실제로 역할 메모리에 있거나 있었다. 역할 메모리는 그래프 밖이므로 `sources` 대신 근거 산문의 인용을 본다.

**확인 절차**

1. `bazel run //tools:query -- CQ-01 --labels --limit 0 --bind '?plane=agt:MemoryChunk'` 로 `memory` 지식 종류의 살아 있는 관측 목록과 행 수를 얻는다.
1. 주제 지식 종류(요구·결정·규범 절·기준) 단위 지식 중 `sources`·`prov:wasDerivedFrom` 이 그 관측 IRI 를 가리키는 것이 있는지 `grep -r` 로 본다.
1. `grep -n '반영됨\|규칙의 자리' .claude/agent-memory/*/*.md` 로 저장소 안 역할 메모리(git 추적)가 주제 지식으로 옮겼다고 적은 교훈을 찾고, 그 줄이 가리키는 결정·규범 절·요구를 열어 근거 슬롯이 그 교훈을 인용하는지 본다.
1. `grep -rln '역할 메모리' kb/dev/decision kb/dev/norm kb/dev/requirement` 로 거꾸로 역할 메모리를 인용하는 단위 지식을 찾고, 인용된 교훈이 역할 메모리 파일에 있는지 본다. 파일에서 지워졌으면 `git log -S '<교훈 문구>' -- .claude/agent-memory/` 로 그 교훈이 있었던 커밋을 찾는다.
1. orchestrator 의 역할 메모리는 저장소 밖 Claude 메모리이므로, 사람이 orchestrator 호스트에서 그 메모리 디렉토리를 열어 3·4단계와 같은 대조를 한다.
1. 승격 규칙이 결정 `p11-memory-promotion-rule`·`p11-lesson-promotion` 으로 적혀 있고 status 가 stable 인지 본다. 없으면 규칙 없는 상태이고 성립이 아니다.
1. 판단을 관측으로 남긴다.

**등급** — C 다. 단기기억·장기기억 두 자리의 존재는 기계가 보장하고 승격 사례와 규칙의 유무는 사람이 본다.

테스트 케이스를 두지 않는다. `memory` 지식 종류의 존재와 append-only 는 테스트 케이스 `observations-append-only` 가 이미 관측하고, 승격 자체는 실행 명령으로 판정되지 않는다. 판정의 원본은 `kb/dev/decision/p11-memory-promotion-rule/conclusion.md` 와 이 절차다.
