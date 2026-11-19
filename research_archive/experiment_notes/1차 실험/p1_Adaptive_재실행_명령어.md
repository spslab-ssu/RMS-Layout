# p1 Adaptive 재실행 안내

## 목적

1차 실험에 사용한 `Data/demands/exp_random` 중 `s01`, `s02` 결과에서 `runtime_seconds`가 300초를 초과하는 이상 기록이 확인되었다. 기존 실험 결과를 덮어쓰지 않고 p1의 해당 랜덤 인스턴스에 대해 Adaptive 모델만 별도 폴더에서 다시 실행한다.

재실행 모델:

- `base_adaptive`
- `network_adaptive`

실험 조건:

- Time limit: 300초
- MIP gap: 5%
- 기존 p1 랜덤 demand, layout, utilization, seed 유지
- `high`, `low` overlap 조건은 실행하지 않음
- utilization은 `0.5`, `0.75`, `1.0`만 사용
- 부품 수는 p1만 사용
- layout은 `layout_18`, `layout_22`, `layout_32`, `layout_37`을 모두 사용

## 실행 명령어

RMS-Layout 폴더에서 다음 명령어를 실행한다.

```bash
cd "/Users/miles/Documents/02_학부연구생/01_RMS/03_Development/RMS-Layout"

python3 exp/run_experiments.py \
  --manifest Data/demands/exp_random/manifest.csv \
  --part 1 \
  --overlap random \
  --seed 1 \
  --seed 2 \
  --utilization 0.5 \
  --utilization 0.75 \
  --utilization 1.0 \
  --model base_adaptive \
  --model network_adaptive \
  --time-limit 300 \
  --mip-gap 0.05 \
  --output Result/exp_random_s01_s02_rerun
```

위 명령은 `Data/demands/exp_random/manifest.csv`에서 다음 조건만 선택한다.

- part count: 1
- overlap: random
- seed: 1, 2
- utilization: 0.5, 0.75, 1.0
- layout: manifest에 포함된 4개 layout 전체
- model: `base_adaptive`, `network_adaptive`

따라서 총 24개 인스턴스에 대해 2개 모델, 총 48회 실행한다. `high`, `low` overlap 결과와 utilization `1.25`, Base·Network 모델은 실행하지 않는다.

## 결과 위치

```text
Result/exp_random_s01_s02_rerun/p1/summary.csv
```

## 실행 후 확인할 항목

`summary.csv`에서 다음 항목을 확인한다.

1. `runtime_seconds`가 300초를 초과하지 않는지
2. `elapsed_wall_seconds`와 `runtime_seconds`가 크게 불일치하지 않는지
3. `status_name = TIME_LIMIT`인 행이 300초 부근인지
4. `experiment_id`, `layout_name`, `model`이 기존 p1 결과와 일치하는지
5. 재실행 결과의 `mip_gap`과 objective가 정상적으로 기록되었는지

## 기존 결과 반영 방법

재실행 결과 검증이 끝난 뒤 기존 `1_summary.csv`에서 랜덤 시드 조건에 해당하는 다음 모델의 p1 행만 교체한다.

- `base_adaptive`
- `network_adaptive`

Base와 Network 결과는 기존 값을 유지한다. 검증 전에는 기존 `1_summary.csv`를 직접 덮어쓰지 않는다.

## 주의사항

- 출력 폴더를 기존 `Result/exp`로 지정하면 기존 결과와 섞일 수 있으므로 `Result/exp_p1_adaptive_rerun`을 사용한다.
- 실행 중 터미널을 종료하면 일부 조건만 저장될 수 있다.
- 실행 완료 후 `summary.csv`의 행 수와 모델별 행 수를 확인한 다음 기존 결과와 병합한다.
