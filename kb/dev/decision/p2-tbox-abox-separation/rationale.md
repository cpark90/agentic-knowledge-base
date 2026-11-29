---
id: https://agentic-knowledge-base.dev/id/chunk/4871c59c-3704-4224-93a7-7c5047598130
type: decision
level: logical
title_ko: 변경률과 편집 권한이 다른 것을 한 파일에 둘 수 없다
title: Different change rates and edit rights cannot share a file
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-repo-layout-holds, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: claude/fable-5, at: 2026-09-10T18:00:00+09:00}
part_of: https://agentic-knowledge-base.dev/id/composite/066baab4-8fef-4903-ac08-2d2c9d37f233
---
**근거** (노트 2.4절) — 일상 작업은 전부 A-Box를 쓴다. 개체 하나를 만들려고 T-Box 파일을 열어야 하면 어휘가 매일 흔들리고, 어휘를 흔들 권한이 없는 에이전트가 개체를 만들지 못한다.

파일이 갈라져 있으면 편집 권한을 파일 단위로 줄 수 있다 — 3.6절 ODD 편집 통제와 같은 수준의 통제가 어휘에도 적용된다.

T-Box는 프로젝트를 넘어 재사용되고 A-Box는 프로젝트 안에 머문다. 분리는 그 경계를 파일로 만든 것이다.
