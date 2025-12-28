# 기술 요구사항 정의서 (TRD)

**Project:** Data Analyst Agent
**Based on:** PRD v1.0 (MVP)
**Technical Lead:** (Your Name/Role)

## 1. 시스템 아키텍처 개요 (System Architecture)

본 시스템은 **Python** 기반의 단일 컨테이너 애플리케이션으로 구성됩니다. 사용자의 입력을 받아 LLM(Large Language Model)이 분석 코드를 생성하고, 이를 샌드박스 환경에서 실행하여 결과를 반환하는 구조입니다.

### 1.1 하이 레벨 아키텍처 (High-Level Architecture)

```mermaid
[User] <-> [Streamlit Frontend (UI)] <-> [Backend Logic (Python)]
                                              |
                                     [LangChain Agent Controller]
                                     /           \
                           [OpenAI API (LLM)]   [Python REPL (Execution)]
                                     \           /
                                   [Pandas DataFrame]

```

---

## 2. 최적 기술 스택 선정 (Technology Stack)

MVP의 핵심 목표인 **"빠른 가설 검증"**과 **"구현 속도"**를 위해 아래와 같은 스택을 정의합니다.

| 구분 | 기술 스택 | 선정 이유 |
| --- | --- | --- |
| **Language** | **Python 3.10+** | 데이터 분석 라이브러리(Pandas) 및 AI 생태계(LangChain)와의 호환성 최적화. |
| **Frontend** | **Streamlit** | 별도의 프론트엔드(React 등) 개발 없이 Python만으로 대시보드 UI를 가장 빠르게 구축 가능. |
| **LLM Ops** | **LangChain** | LLM 호출, 프롬프트 템플릿 관리, Python 코드 실행 도구(Tool) 연결을 위한 표준 프레임워크. |
| **Model** | **OpenAI GPT-4o** | 코드 생성 및 자가 수정(Self-Correction) 능력이 가장 뛰어남. (GPT-3.5는 복잡한 Pandas 연산에서 오류율이 높음) |
| **Data Engine** | **Pandas** | CSV 데이터 처리 및 분석의 표준 라이브러리. |
| **Visualization** | **Matplotlib / Seaborn** | LLM이 코드를 생성하기 가장 쉽고 안정적인 정적 시각화 라이브러리. |
| **Auth** | **Google OAuth 2.0** | PRD 요구사항(사내 구글 계정 연동) 충족 및 보안성 확보. |
| **Infra** | **Docker & GCP Cloud Run** | 상태가 없는(Stateless) 컨테이너 구조이므로, 서버리스 환경인 Cloud Run이 비용 및 배포 효율성 측면에서 최적. |

---

## 3. 핵심 기능 기술 명세 (Technical Specifications)

### 3.1 인증 (Authentication)

* **Library:** `streamlit-google-auth` 또는 `google-auth-oauthlib`
* **Flow:**
1. 사용자 접속 시 세션 쿠키 확인.
2. 비로그인 상태일 경우 Google OAuth 로그인 페이지로 리다이렉트.
3. 로그인 성공 시, 이메일 도메인이 사내 도메인(`@company.com`)인지 검증.
4. 검증 실패 시 "접근 권한 없음" 페이지 노출.



### 3.2 파일 업로드 및 데이터 처리 (File I/O)

* **Upload Limit:** PRD에 따라 **500MB**로 제한 (`server.maxUploadSize` 설정).
* **Storage Strategy:**
* **In-Memory (권장):** Streamlit의 `@st.cache_data`를 활용하여 업로드된 파일을 메모리에 캐싱. (보안성 높음, 세션 종료 시 휘발)
* **Validation:** 업로드 직후 `pd.read_csv()`로 읽기를 시도하고, 실패 시 `ParserError` 예외 처리하여 사용자에게 알림.



### 3.3 에이전트 로직 (Agent Logic) - *핵심*

* **Agent Type:** `create_pandas_dataframe_agent` (LangChain Experimental)
* **Prompt Engineering:**
* **System Prompt:** "당신은 전문 데이터 분석가입니다. 데이터의 문맥을 이해하고 시각화 코드를 작성하세요. 한글 폰트 깨짐을 방지하기 위해 `koreanize_matplotlib`을 사용하세요."
* **Visualization Logic:** 사용자 질문이 모호할 경우(PRD 4.2 참조), `df.dtypes`를 확인하여 수치형(Numeric)이면 히스토그램, 범주형(Categorical)이면 바 차트를 추천하는 로직을 Python 조건문으로 선행 처리.


* **Error Handling (Self-Correction):**
* PRD 요구사항(자동 재시도 3회) 구현을 위해 LangChain의 `max_iterations=3` 옵션 설정.
* 코드 실행 예외(`Exception`) 발생 시, 에러 메시지를 LLM에게 다시 전달하여 코드를 수정하도록 유도(Reflexion Pattern).
* 3회 초과 실패 시, `st.error`를 통해 "컬럼명 확인 요망" 힌트 메시지 출력.



### 3.4 시각화 렌더링 (Visualization)

* **Execution:** 에이전트가 생성한 Python 코드는 `PythonAstREPLTool`을 통해 실행됨.
* **Output:** 생성된 `plt.figure` 객체를 Streamlit의 `st.pyplot()`으로 렌더링.
* **Security Note:** `PythonAstREPLTool`은 로컬 환경에서 코드를 실행하므로, Docker 컨테이너 내부는 격리되어야 하며 중요 환경변수 접근을 제한해야 함.

---

## 4. 데이터베이스 및 인프라 (Infrastructure)

### 4.1 데이터 저장소 (Data Storage)

* **No SQL DB:** PRD 범위에 따라 별도 DB를 구축하지 않음.
* **Logging:** 사용자 질의 및 에러 로그는 컨테이너의 `stdout`으로 출력하여 Cloud Logging(또는 AWS CloudWatch)에서 수집.

### 4.2 배포 (Deployment)

* **Docker:** Python 3.10-slim 이미지를 기반으로 경량화.
* **Environment Variables (`.env`):**
* `OPENAI_API_KEY`: LLM 호출용
* `GOOGLE_CLIENT_ID` / `SECRET`: 인증용
* `ALLOWED_DOMAIN`: 접근 허용 도메인


* **CI/CD:** GitHub Actions를 통해 Main 브랜치 푸시 시 Docker Image 빌드 -> Registry 등록 -> Cloud Run 배포 자동화.

---

## 5. 보안 및 제약사항 (Security & Constraints)

1. **데이터 휘발성:** 컨테이너가 재시작되거나 세션이 만료되면 업로드한 데이터는 즉시 메모리에서 삭제되어야 함.
2. **API 비용 관리:**
* 예산 초과 방지를 위해 OpenAI API 사용량 한도(Hard Limit) 설정.
* 동일한 질의에 대한 답변은 `st.cache_data`를 활용하여 API 중복 호출 방지.


3. **코드 실행 샌드박스:** (권장) MVP 이후에는 `E2B`와 같은 샌드박스 환경 도입을 고려하여, AI가 악성 코드(예: `os.system('rm -rf /')`)를 실행하는 것을 원천 차단.

