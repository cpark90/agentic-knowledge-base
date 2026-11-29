---
id: https://agentic-knowledge-base.dev/id/chunk/bc409770-1c74-4552-a3d7-4e2fb9b225ee
type: artifact
level: executable
title_ko: 질의 term-without-module (tools/verify-queries)
title: query term-without-module in tools/verify-queries
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/src-tools-verify-queries}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: process:extract, at: 2026-10-31T18:06:07Z}
layer: process
refines: [https://agentic-knowledge-base.dev/id/chunk/37e80683-8360-469c-9d06-79e62b8071cc, https://agentic-knowledge-base.dev/id/chunk/54aefb11-98b0-4629-9f11-c112ed9948f5, https://agentic-knowledge-base.dev/id/chunk/96966fae-587c-426f-9da7-5233844aa016]
---
**질의** — `tools/verify-queries/term-without-module.rq` 다. 10줄이고 이 단위 지식은 추출 생성물이다. 질의 파일 하나가 단위 지식 하나이므로 링크와 가정의 자리가 이 단위 지식이다.

<!-- 인용 시작: 소스 파일에서 그대로 옮긴 코드 — 생성기는 원문을 고쳐 쓰지 않는다 -->
```sparql
# 안티패턴: 모듈 정보가 없는 agt: 용어 — 타입이 선언된 agt: 용어에 rdfs:isDefinedBy 가 없다 (유저 결정 Q231-a)
# 결과 행 하나 = 위반 하나. rdfs:isDefinedBy 는 생성 그래프 //kb/ontology:module_terms 가 모듈 파일에서 낸다. 그 그래프가 게이트 입력에서
# 빠지면 용어마다 행이 나와 실패한다 — CQ-30 의 homonym 이 같은 모듈 판별을 잃고 조용히 0행을 내는 것을 여기서 막는다.
# 첫 실행(2026-11-28, agt: 용어 284): 0.
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT DISTINCT ?term WHERE {
  ?term a ?type .
  FILTER(isIRI(?term) && STRSTARTS(STR(?term), "https://agentic-knowledge-base.dev/agt/"))
  FILTER NOT EXISTS { ?term rdfs:isDefinedBy ?module }
} ORDER BY ?term
```
<!-- 인용 끝 -->
