# Datacheck

## Data Analyst Agent

LangChain + Streamlit 기반 데이터 분석 어시스턴트입니다. CSV 파일 업로드 후 자연어 질의만으로 시각화와 통계 요약을 제공합니다.

## 주요 기능

- Google OAuth 2.0 인증 및 허용 도메인 검증
- 최대 500MB CSV 업로드 검증과 `st.cache_data` 기반 파싱
- 모호한 질문 감지 시 데이터 타입 기반 차트 추천
- LangChain `create_pandas_dataframe_agent` + OpenAI를 활용한 코드 생성/재시도
- 디자인 시스템(`DesignSystem.md`, `designrule.mdc`)을 반영한 Streamlit UI

## 개발 환경

- Python 3.13 (Rye 관리)
- Streamlit, LangChain, LangChain-Experimental, pandas, matplotlib, seaborn
- 테스트 도구: pytest, pytest-cov, ruff, mypy

## 초기 세팅

1. [Rye 설치](https://rye-up.com/guide/installation/).
2. 의존성 동기화:
   ```bash
   rye sync
   ```
3. `.env.example`을 복사해 `.env`를 작성하고 OpenAI/Google OAuth 정보를 채웁니다.

## 실행 방법

```bash
rye run streamlit run src/app/main.py
```

## 테스트 & 품질 점검

```bash
rye run pytest
rye run ruff check .
rye run mypy .
```

## 폴더 구조

- `src/app`: Streamlit UI 및 컴포넌트
- `src/datacheck/*`: 설정, 모델, 서비스, 유틸
- `config/`: 설정 및 로깅 템플릿
- `docs/`: 문서 인덱스 및 PRD/TRD/DesignSystem 참조
- `tests/`: pytest 기반 단위 테스트
