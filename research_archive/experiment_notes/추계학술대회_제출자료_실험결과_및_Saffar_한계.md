# 추계학술대회 제출자료 보완안

## 1. 문서 목적

현재 제출자료의 흐름을 유지하면서 다음 내용을 보완한다.

1. Saffar 논문의 연구 범위와 한계
2. 본 연구가 Saffar 모델에서 확장한 내용
3. 1·2·3차 실험의 역할과 결과
4. 기존 고정 layout 대비 Adaptive layout의 효과
5. 결과를 과장하지 않는 결론과 향후 연구

현재 제출자료는 다음 구조로 되어 있다.

```text
연구 배경
  -> 연구 목적
  -> 해결 방법
  -> 기대 효과
  -> 결론
  -> 참고문헌
```

이 흐름은 유지하되, `연구 목적`, `실험 설계`, `결과 비교`, `결론`을 구체화한다.

## 2. Saffar 논문의 역할

본 연구의 기준 논문은 다음과 같다.

- Saffar, Moghaddam, Huang (2025)
- *Dynamic layout design for scalable reconfigurable manufacturing systems*
- International Journal of Production Research, 63(17), 6530–6552

Saffar 논문은 수요와 제품 mix가 period별로 달라지는 RMS에서 RMT 구매, configuration
변경, 영구 설치 위치, material flow를 함께 결정하는 MILP 모델을 제안한다.

논문의 핵심 특징은 다음과 같다.

- 여러 생산 period를 고려
- part family의 수요와 operation sequence 반영
- RMT의 구매와 auxiliary module 변경 허용
- 설치 위치와 material handling cost 고려
- configuration 변경을 통한 RMS의 capacity 대응 분석

### 2.1 Saffar 논문이 정의한 문제

Saffar 논문은 하나의 part family를 생산하는 RMS에서 다음 의사결정을 통합한다.

1. 어떤 RMT를 구매할 것인가?
2. 구매한 RMT를 어느 location에 설치할 것인가?
3. 각 period에 RMT가 어떤 configuration과 operation을 수행할 것인가?
4. configuration 변경을 위해 어떤 auxiliary module을 추가하거나 제거할 것인가?
5. 연속 operation 사이의 material flow를 어떻게 연결할 것인가?

목적함수는 다음 비용의 합을 최소화한다.

```text
총비용 = RMT 구매비용
       + configuration 재구성비용
       + material handling cost(MHC)
```

따라서 Saffar 모델은 단순히 한 번의 설비배치를 결정하는 정적 layout 문제가 아니라,
period별 수요 변화에 대응하기 위한 구매·configuration·material flow 의사결정을 함께
다루는 동적 RMS layout 모델이다.

### 2.2 문제 입력과 의사결정 구조

| 구분 | 내용 |
|---|---|
| Location | RMT를 설치할 수 있는 위치와 start/end 지점 |
| Configuration | operation, module 구성, 생산능력, 비용 |
| Operation | 제품이 거쳐야 하는 공정과 선후관계 |
| Period | 서로 다른 demand가 적용되는 생산기간 |
| Demand | part별·period별 생산수요 |
| Distance | location 사이의 Manhattan distance |

논문 모델의 의사결정 흐름은 다음과 같다.

```text
Demand와 operation sequence
        -> operation별 필요 capacity
        -> RMT 구매와 configuration 선택
        -> 고정 location 배치
        -> operation 간 material flow
        -> 구매비용 + 재구성비용 + MHC
```

### 2.3 Saffar 논문의 주요 기여

1. 수요와 product mix 변화를 여러 production period로 표현했다.
2. RMT 구매, 영구 설치 위치, configuration 변경을 하나의 MILP로 통합했다.
3. operation 간 material flow와 MHC를 목적함수에 포함했다.
4. hypothetical example과 case study를 통해 period별 configuration과 layout 의사결정을
   검증했다.

이 때문에 본 연구는 Saffar 모델을 단순 비교 대상이 아니라, 동적 RMS layout 연구의
기준 모델로 사용한다.

## 3. Saffar 논문의 한계와 연구 확장 지점

아래 내용은 논문이 잘못되었다는 의미가 아니라, Saffar 모델이 설정한 연구 범위와 본
연구가 확장하는 지점을 구분한 것이다.

### 3.1 RMT 설치 위치가 전체 기간 동안 고정됨

Saffar 논문은 RMT가 특정 위치에 설치되면 이후 period에도 위치가 변하지 않는다고 가정한다.
Period 사이에는 configuration과 auxiliary module만 변경할 수 있다.

이 가정의 의미:

- 기존 layout의 장비 위치는 고정
- period별 생산 흐름이 변해도 장비 위치는 유지
- layout 자체의 relocation에 따른 추가 개선 가능성은 평가하지 않음

본 연구의 확장:

> period 사이의 RMT relocation을 허용해 장비 기능뿐 아니라 장비 위치도 생산조건에 맞춰
> 변경할 수 있는 Network Adaptive layout을 제안한다.

### 3.2 수요 예측이 정확하다고 가정

Saffar 논문은 전체 planning horizon의 demand가 시작 시점에 알려져 있고, forecast가
100% 정확하다고 가정한다.

따라서 다음 불확실성은 직접 다루지 않는다.

- 수요 예측 오차
- 갑작스러운 수요 변화
- 확률적 demand
- machine failure 또는 availability 변화
- 작업시간과 생산율의 변동

본 연구의 현재 실험도 우선 deterministic demand를 사용한다. 다만 향후에는 수요 시나리오,
robust optimization, stochastic programming으로 확장할 수 있다.

### 3.3 Material handling route가 최단거리 기준으로 결정됨

Saffar 논문은 RMT 사이의 material flow가 두 장비 사이의 shortest-distance route를 따라
이동한다고 가정한다.

이 방식의 한계:

- 여러 flow가 같은 경로에 집중될 수 있음
- 경로 혼잡과 병목이 반영되지 않음
- AGV, 운반 인력, 통로 capacity가 고려되지 않음
- 최단거리와 실제 feasible route가 다를 수 있음

본 연구의 현재 모델도 논문 기준의 distance-based MHC를 사용한다. 따라서 현재 결과는
“운반량 × 거리” 기준의 layout 효과를 비교하는 결과이며, 실제 통로 혼잡까지 포함한 물류
시스템 최적화 결과로 해석하지 않는다.

### 3.4 단일 part family와 사전에 정해진 operation sequence 중심

Saffar 논문은 하나의 part family를 대상으로 하며, 각 part의 operation sequence가 사전에
정해져 있다고 가정한다. Operation sequence가 유사한 part family를 중심으로 모델을
구성한다.

따라서 다음과 같은 복잡한 production mix는 제한적으로만 다룬다.

- 서로 매우 다른 operation sequence를 갖는 다수 제품
- 새로운 operation의 동적 추가
- routing 변경 또는 alternative process plan
- 여러 part family의 동시 생산

본 연구의 3차 실험에서는 high/low overlap sequence를 구분해 sequence 구조가 Adaptive
효과에 미치는 영향을 분석한다.

### 3.5 가상의 소규모 사례 중심 검증

논문은 제안 모델의 작동을 보이기 위해 hypothetical example과 case study를 사용한다.
따라서 실제 공장 데이터에 존재하는 다음 요소는 제한적으로만 반영된다.

- 실제 설비 availability
- 작업자와 운반자원
- 통로 및 안전거리
- 장비 고장과 유지보수
- 실제 reconfiguration lead time
- 현장 적용을 위한 layout 변경 제약

본 연구 역시 논문 Table 2 기반 데이터를 출발점으로 삼지만, 부품 수·layout·utilization·
sequence overlap을 조절한 실험 데이터를 생성해 모델의 조건별 거동을 추가로 검증한다.

### 3.6 Full relocation의 계산 복잡도 문제

Saffar의 고정 위치 가정은 layout relocation 변수를 포함하지 않기 때문에 layout 상태
전이의 조합 폭발을 피할 수 있다.

반대로 본 연구의 Network Adaptive는 period 사이에 다수의 위치 전환을 허용한다.

- transition arc 수 증가
- 이진변수 증가
- branch-and-bound 탐색공간 증가
- time limit에서 최적성 증명 어려움

따라서 Adaptive layout은 비용 개선 가능성을 제공하지만, 계산 측면에서는 distance-limited
또는 transition-limited 모델이 필요하다.

### 3.6.1 논문 formulation의 상태 전이 표현과 Network 개선

Saffar의 기본 MILP는 period별 장비 상태와 configuration 변경을 여러 이진변수로 표현한다.
대표적으로 다음 의사결정이 개별 변수와 연결 제약식으로 구성된다.

- `x`: 특정 location에 특정 configuration의 RMT를 구매·설치했는지 표현
- `s`: 특정 period에 특정 location의 RMT가 특정 configuration과 operation을 수행하는지 표현
- `y`: 이전 configuration에서 현재 configuration으로 변경되었는지 표현
- `v`: RMT와 operation 사이의 생산 flow 표현

이 구조는 모델의 논리적 의미를 명확하게 표현할 수 있다는 장점이 있다. 그러나 period가
증가하거나 configuration과 operation 수가 증가하면 다음 상태 연결을 많은 이진변수와
제약식으로 반복해서 관리해야 한다.

```text
이전 period의 configuration
        + 현재 period의 configuration
        + configuration 변경 여부
        + operation 수행 여부
        -> 여러 이진변수 간 연결 제약
```

본 연구는 이 상태 전이 부분을 Network Flow 구조로 reformulation한다.

```text
Saffar MILP:
period별 상태 이진변수 + configuration 변경 이진변수 + 연결 제약

본 연구 Network:
가능한 상태 = node
가능한 상태 전환 = arc
전체 planning horizon의 선택 = start-to-end path
```

Network reformulation에서 같은 역할을 하는 의사결정은 대응되는 node·arc flow 변수로
표현한다. 즉, 단순히 이진변수의 이름을 바꾸는 것이 아니라, period 간 상태 전이를
가능한 arc 집합으로 구조화하고 선택된 arc들이 하나의 경로를 이루도록 한다.

이 접근의 핵심 개선은 변수 수를 항상 줄이는 데 있지 않다. 실제로 Network 모델은 추가적인
node와 arc를 표현하기 때문에 변수 수가 증가할 수도 있다. 대신 상태 전이의 연결 구조를
명시적으로 만들고, 불가능한 전이를 사전에 제거해 LP relaxation과 branch-and-bound 탐색의
효율을 개선하는 데 목적이 있다.

1차 실험에서 이 개선을 다음 지표로 검증했다.

- Network의 OPTIMAL 도달 횟수: Base `39`회 -> Network `49`회
- p3 평균 MIP gap: `3.08%` -> `1.45%`
- p5 평균 MIP gap: `3.04%` -> `1.56%`
- p7 평균 MIP gap: `2.59%` -> `1.80%`

따라서 본 연구의 Network 모델은 Saffar 논문의 문제와 목적함수를 바꾸는 것이 아니라,
논문에서 사용한 period별 상태 및 configuration 전이 의사결정을 더 구조적인 Network
Flow 표현으로 재정식화한 것이다.

### 3.7 한계에서 연구 질문으로의 연결

Saffar 논문의 가정을 정리하면 본 연구의 연구 gap은 다음과 같다.

| Saffar 모델의 범위 | 본 연구의 질문 |
|---|---|
| RMT location이 전체 기간에서 고정 | location까지 period별로 바꾸면 MHC가 줄어드는가? |
| configuration 변화 중심 | configuration과 location 변화를 함께 허용하면 어떤가? |
| 상태와 configuration 전이를 개별 이진변수와 연결 제약으로 표현 | node–arc Network Flow로 상태 전이를 구조화하면 계산성능이 개선되는가? |
| deterministic demand | 생산조건과 sequence가 달라질 때 효과가 유지되는가? |
| shortest-distance material flow | relocation 효과가 실제 비용 구성에서 나타나는가? |
| 단일 모델 검증 | Base, Network, Adaptive 모델의 계산성능 차이는 무엇인가? |

본 연구의 목적은 Saffar 모델의 모든 가정을 한 번에 제거하는 것이 아니다. 먼저 장비
location 고정 가정을 완화하고, Network reformulation과 단계별 실험을 통해 Adaptive layout의
효과와 계산 부담을 분리해 검증하는 것이다.

### 3.8 한계와 연구 개선의 대응 관계

발표자료에서는 Saffar의 한계와 본 연구의 개선을 다음처럼 연결한다.

| Saffar 모델의 한계 또는 범위 | 본 연구의 개선 | 검증 실험 |
|---|---|---|
| period 사이 RMT 위치 고정 | Network Adaptive에서 period별 relocation 허용 | 2차·3차 실험 |
| 상태·configuration 전이를 개별 이진변수로 표현 | node–arc–path Network Flow reformulation | 1차 실험 |
| configuration 변화와 location 변화를 분리해서 다루기 어려움 | configuration transition과 location transition을 함께 표현 | Network Adaptive 모델 |
| 변화하는 sequence 구조의 효과가 제한적으로 분석됨 | high/low overlap과 seed별 sequence 생성 | 3차 실험 |
| deterministic 수요 중심 | utilization, period, 부품 수 조건을 변경한 시나리오 실험 | 2차·3차 실험 |
| shortest-distance flow로 실제 혼잡 미반영 | 현재는 기준을 유지하고, route congestion은 후속 연구로 설정 | 향후 연구 |

이 표의 핵심은 Saffar 논문을 단순히 “한계가 있는 기존 연구”로 표현하는 것이 아니라,
각 모델링 범위를 우리 연구의 개선 방향과 실험으로 연결하는 것이다.

발표자료에는 다음 문장으로 연결한다.

> Saffar 모델은 RMS의 구매·configuration·고정 location 결정을 통합했다. 본 연구는 이를
> 기준으로 Network Flow reformulation을 적용하고, period 사이 RMT relocation을 허용해
> 변화하는 작업 흐름에 대응하는 Adaptive layout으로 확장한다.

## 4. 본 연구의 확장 내용

| 구분 | Saffar 모델 | 본 연구 |
|---|---|---|
| 장비 configuration 변경 | 허용 | 허용 |
| 장비 구매 | 허용 | 허용 |
| 장비 영구 설치 위치 | 기간 전체 고정 | period별 변경 가능 |
| 모델 표현 | 기본 MILP | Base MILP와 Network Flow 비교 |
| Adaptive layout | 미적용 | Network Adaptive 적용 |
| operation sequence | 논문 사례 중심 | overlap과 seed별 sequence 변화 분석 |
| 계산 비교 | 제안 MILP 중심 | Base, Network, Adaptive 조합 비교 |
| 수요 조건 | 논문 사례와 sensitivity | 부품 수·layout·utilization·period 확장 |
| route | shortest-distance 기반 | 동일 기준, 향후 congestion 확장 가능 |

본 연구의 contribution은 Saffar 모델을 단순히 다시 구현하는 것이 아니라, 다음 세 단계로
확장하는 데 있다.

1. 논문 기반 Base MILP 재현
2. 재구성 의사결정을 Network Flow로 reformulation
3. period별 장비 relocation을 허용하는 Adaptive layout으로 확장

## 5. 1차 실험: Network reformulation 검증

### 목적

Adaptive 효과를 분석하기 전에 Network formulation이 기존 Base MILP보다 계산적으로
유리한지 확인한다.

### 비교 모델

- Base vs Network
- Base + Adaptive vs Network + Adaptive

### 결과

| 지표 | Base | Network |
|---|---:|---:|
| OPTIMAL 횟수 | 39 | 49 |
| p3 평균 MIP gap | 3.08% | 1.45% |
| p5 평균 MIP gap | 3.04% | 1.56% |
| p7 평균 MIP gap | 2.59% | 1.80% |

Adaptive 모델에서도 다음 결과가 확인되었다.

- Base Adaptive OPTIMAL: 6회
- Network Adaptive OPTIMAL: 14회
- Network Adaptive가 모든 부품 수에서 더 낮은 평균 MIP gap

### 발표용 해석

> Network reformulation은 변수 수를 줄이는 방식은 아니지만, 재구성 의사결정의 구조를
> Network Flow로 표현해 중대형 문제에서 더 낮은 MIP gap과 높은 최적해 도달률을 보였다.

1차 실험의 역할은 Adaptive 효과를 직접 증명하는 것이 아니라, 이후 비교의 기준이 되는
Network 모델의 계산적 타당성을 검증하는 것이다.

## 6. 2차 실험: Adaptive layout 기본 효과 검증

### 목적

Network 모델을 기준으로 period 사이 relocation을 허용하면 기존 고정 layout보다 비용이
감소하는지 확인한다.

### 결과

- 16개 조건 중 14개에서 Adaptive Objective가 낮음
- 평균 Objective 감소량: `50.56`
- 평균 MHC 감소량: `50.75`
- 평균 MHC 감소율: 약 `0.44%`

### 대표 개선 조건

조건:

- 5개 부품
- layout18
- utilization 1.0
- seed2

| 지표 | Network | Network Adaptive | 변화 |
|---|---:|---:|---:|
| Objective | 30,002 | 29,827 | `0.583% 감소` |
| MHC | 12,852 | 12,680 | `1.34% 감소` |

### 발표용 해석

> 동일한 생산조건에서 relocation을 허용한 Adaptive layout은 16개 중 14개 조건에서 기존
> 고정 layout보다 낮은 제한시간 내 Objective를 찾았고, MHC도 감소시켰다.

대부분의 Adaptive 결과가 `TIME_LIMIT`이므로 “최적해를 항상 개선했다”고 표현하지 않는다.
정확한 표현은 “동일한 제한시간 내 더 낮은 incumbent solution을 찾았다”이다.

## 7. 3차 실험: 효과가 강한 조건과 계산 한계

### 목적

부품 수, layout, sequence overlap, period, seed를 확대해 Adaptive 효과가 강해지는 환경을
분석한다.

### MHC 기준 결과

| 조건 | 평균 MHC 감소량 |
|---|---:|
| High overlap | 42.00 |
| Low overlap | 21.67 |
| 3개 부품 | 83.69 |
| Layout27 | 34.84 |

### 대표 최대 개선 조건

- 3개 부품
- low overlap
- 2 periods
- layout27
- seed3

| 지표 | Network | Network Adaptive | 변화 |
|---|---:|---:|---:|
| Objective | 40,076 | 39,586 | `1.22% 감소` |
| MHC | 12,496 | 11,976 | `4.16% 감소` |

이 조건은 두 모델 모두 `TIME_LIMIT`이므로 최적해 간 확정적인 비교가 아니라 제한시간 내
incumbent 비교이다.

### 계산성능 한계

| 지표 | Network Adaptive 변화 |
|---|---:|
| Network 대비 변수 수 | 약 12.15배 |
| 평균 MIP gap | 약 3.00%p 증가 |
| OPTIMAL 도달 | 12/108 |
| 평균 runtime | 약 1,633초 |

### 발표용 해석

> 작업 sequence의 공통성이 높고 period별 배치 변화가 필요한 환경에서 Adaptive의 MHC
> 감소 가능성이 커지는 경향을 확인했다. 동시에 full adaptive transition arc는 모델 규모와
> 계산 난도를 크게 증가시켰다.

## 8. 제출자료 페이지별 보완 내용

### Page 5. RMS 동적 설비배치 문제

현재 작성된 Saffar 기반 문제 정의를 유지한다. 아래 문장을 추가한다.

> Saffar 모델은 RMT의 configuration과 구매·재구성을 결정하지만, 한번 설치된 RMT의
> 위치는 전체 planning horizon 동안 고정된다. 본 연구는 이 고정 위치 가정을 완화한다.

### Page 6. 연구 목적

상단에는 Saffar 논문과 연구 gap을 작성한다.

> Saffar(2025)는 수요와 product mix 변화에 대응하는 RMS의 구매, configuration, 고정
> 설치 위치를 최적화했다. 그러나 period 사이의 RMT relocation은 고려하지 않았다.

Saffar 모델의 상태와 configuration 전이는 period별 이진변수와 연결 제약식으로 표현된다.
본 연구는 이 전이 구조를 node–arc Network Flow로 reformulation하여 가능한 상태와 전이를
경로로 표현한다.

```text
Saffar: period별 상태 이진변수 + configuration 전이 이진변수
본 연구: 상태 = node, 상태 전이 = arc, 전체 계획 = start-to-end path
```

하단에는 연구 질문을 작성한다.

> Saffar 모델의 상태 전이를 Network Flow로 구조화하고 period별 RMT relocation을 허용하면,
> 변화하는 작업 흐름에서 기존 고정 layout보다 MHC와 제한시간 내 해 품질을 개선할 수 있는가?

### Page 7. Network Flow

오른쪽 빈 영역에 다음 내용을 넣는다.

| 기준 모델 | Network Flow 모델 |
|---|---|
| period별 의사결정을 개별 변수로 표현 | 상태를 node, 전환을 arc로 표현 |
| 상태 변화 연결이 제약식에 분산됨 | 시작부터 종료까지 path로 표현 |
| 재구성 흐름을 직접 확인하기 어려움 | period별 configuration 경로를 시각적으로 확인 |

### Page 8~10. Adaptive Layout

다음 메시지를 유지한다.

> 기존 RMS는 configuration을 재구성할 수 있지만 설치 위치는 고정된다. 본 연구는 period별
> 생산조건에 따라 RMT의 위치까지 조정한다.

그림의 범례:

- 검은색 RMT: 위치가 유지된 장비
- 빨간색 RMT: 위치가 변경된 장비
- 화살표: relocation
- 빈 칸: 설치 가능한 위치

### Page 11. 실험 설계와 목적함수

왼쪽 4개 모델 구조는 유지한다.

- Base vs Network: Network reformulation 검증
- Base + Adaptive vs Network + Adaptive: Adaptive 환경에서 reformulation 검증
- Network vs Network + Adaptive: Adaptive layout의 직접 효과 검증

오른쪽에는 목적함수를 다음과 같이 작성한다.

```text
min 구매비용 + 재구성비용 + relocation 비용 + MHC
```

평가지표:

- OPTIMAL 도달 횟수
- MIP gap
- runtime
- Objective
- MHC

### Page 12. 결과 비교

왼쪽에는 2차 실험 결과를 넣는다.

> Adaptive Objective 우수 조건: 14/16  
> 평균 Objective 감소: 50.56  
> 평균 MHC 감소: 50.75

오른쪽에는 대표 조건의 layout 변화를 넣는다.

- `p5 / layout18 / utilization 1.0 / seed2`
- Objective: `30,002 -> 29,827`
- MHC: `12,852 -> 12,680`

하단에 3차 실험의 조건별 MHC 비교를 추가한다.

- High overlap: `42.00` 감소
- Low overlap: `21.67` 감소

### Page 13. 기대효과

기존의 AS-IS/To-Be 구조를 유지하면서 다음 세 가지 효과를 작성한다.

1. **물류비 절감**: period별 작업 흐름에 맞춰 장비를 배치해 MHC 감소
2. **수요 변화 대응**: 제품 mix와 수요 변화에 맞춰 layout을 재구성
3. **설비 투자 의사결정 지원**: 신규 장비 구매와 relocation의 비용 효과 비교

### Page 14. 결론

왼쪽 `전체 비교`:

1. Network reformulation은 Base보다 중대형 문제의 MIP gap과 최적해 도달률을 개선
2. Network Adaptive는 2차 실험에서 16개 중 14개 조건의 제한시간 내 Objective를 개선
3. MHC 기준으로는 high overlap과 3개 부품 조건에서 효과가 상대적으로 큼

오른쪽 `한계점`:

- Adaptive full transition arc로 인해 모델 변수 수와 계산시간 증가
- TIME_LIMIT 결과가 많아 모든 Objective 개선을 최적해로 확정할 수 없음
- deterministic demand와 shortest-distance route 가정
- 실제 통로 혼잡, 운반자원, 장비 고장 미반영

오른쪽 `향후 연구`:

- relocation distance 제한
- period별 relocation 횟수 제한
- transition arc 축소 또는 후보 arc 생성
- 확률적·robust demand
- route congestion과 운반자원 capacity 반영

## 9. 최종 결론 문장

> 1차 실험에서는 Network reformulation이 기존 Base MILP보다 중대형 문제에서 우수한
> 계산성능을 보임을 확인했다. 2차 실험에서는 Network Adaptive가 기존 고정 layout보다
> 16개 중 14개 조건에서 낮은 제한시간 내 Objective를 찾았고 평균 MHC도 감소시켰다.
> 3차 실험에서는 작업 sequence의 overlap이 높고 period별 배치 변화가 필요한 환경에서
> MHC 감소 효과가 상대적으로 커지는 경향을 확인했다. 따라서 Adaptive layout은 모든
> 환경에 무조건 적용하는 것이 아니라, 생산조건 변화와 작업 흐름 특성이 큰 RMS 환경에
> 선택적으로 적용하는 것이 효과적이다.

## 10. Saffar 논문과 본 연구의 차이 요약

| 구분 | Saffar 논문 | 본 연구 |
|---|---|---|
| 장비 위치 | 전체 기간 고정 | period별 relocation 가능 |
| configuration | period별 변경 | period별 변경 |
| 모델 표현 | MILP | Base MILP와 Network Flow 비교 |
| Adaptive layout | 미고려 | Network Adaptive로 확장 |
| 수요 | deterministic, 정확한 forecast | 동일 기준 후 조건별 demand·sequence 확장 |
| sequence | part family별 사전 정의 | overlap 수준과 seed별 sequence 변화 분석 |
| material flow | shortest-distance route | 동일 기준, 향후 congestion 확장 가능 |
| 검증 | hypothetical case와 case study | 1·2·3차 비교 실험과 조건별 분석 |

본 연구의 차별점은 Saffar 모델의 가정을 부정하는 데 있지 않다. Saffar 모델을 기준으로
재현한 뒤, 고정 위치 가정을 완화하고 Network reformulation과 Adaptive layout의 효과를
분리해 검증하는 데 있다.
