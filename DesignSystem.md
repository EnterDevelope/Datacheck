# Data Analyst Agent - Desktop Design Specification (v2.0)

## 1. Layout & Grid Strategy (Desktop Optimized)

**Two-Column Fixed Layout**

* **Structure:** `display: grid` (Sidebar + Main).
* **Col 1 (Sidebar):** Fixed `320px` (확장된 너비로 정보 가독성 확보).
* **Col 2 (Main):** `1fr` (Fluid width).


* **Main Container Constraint:**
* **Wrapper:** `margin: 0 auto`, `width: 100%`.
* **Max-width:** `1200px` (Wide Desktop 대응, 차트 가독성 최적화).
* **Padding:** `padding: 40px 60px` (데스크탑 환경에 맞는 넉넉한 여백).



**Grid Specs (Main Content)**

* **Columns:** 12
* **Gutter:** 32px (2rem)
* **Vertical Rhythm:** 8px Base Unit.

**Z-index Strategy**

* **Layer 10:** Sticky Input Area (Bottom).
* **Layer 20:** Header / Tooltips.
* **Layer 50:** Modal / Overlay.

---

## 2. Typography & Color Tokens (Analytical Clarity)

**Font Stack**

* **Primary:** `Inter`, `Pretendard`, system-ui.
* **Monospace:** `JetBrains Mono` (코드 및 데이터 테이블용).

**Desktop Scale (High Density)**
데스크탑의 높은 해상도를 고려하여, 가독성을 유지하면서 정보 밀도를 높입니다.

* **text-xs:** 12px / 1.5 (메타데이터, 캡션)
* **text-sm:** 13px / 1.5 (보조 텍스트)
* **text-base:** 15px / 1.6 (본문, 채팅 메시지 - 기존 16px 대비 축소하여 밀도 향상)
* **text-lg:** 18px / 1.4 (섹션 타이틀)
* **text-xl:** 24px / 1.2 (메인 헤더)

**Color System: "Analytical Clarity"**
순수 회색 대신 차가운 지성을 상징하는 Slate 계열과 깊이 있는 Indigo를 사용합니다.

**A. Brand & Action (Identity)**

* **brand-50:** `#EEF2FF` (Active Background)
* **brand-100:** `#E0E7FF` (Hover Background)
* **brand-500:** `#6366F1` (Primary Brand / Focus Ring)
* **brand-600:** `#4F46E5` (Primary Button / User Bubble)
* **brand-700:** `#4338CA` (Active State)

**B. Neutral & Surface (Base)**

* **bg-canvas:** `#FFFFFF` (Main Content, Chart BG)
* **bg-subtle:** `#F8FAFC` (Sidebar, App BG - Cool Tone)
* **border-dim:** `#E2E8F0` (Default Divider)
* **border-medium:** `#CBD5E1` (Input Border)
* **text-heading:** `#0F172A` (Titles - Strong Contrast)
* **text-body:** `#334155` (Chat Text)
* **text-subtle:** `#94A3B8` (Placeholder, Meta)

**C. Data Visualization Palette (Chart Specific)**

* **viz-primary:** `#6366F1` (Indigo - Main Data)
* **viz-secondary:** `#0EA5E9` (Sky - Compare 1)
* **viz-tertiary:** `#10B981` (Emerald - Compare 2/Positive)
* **viz-quaternary:** `#F43F5E` (Rose - Compare 3/Negative)

---

## 3. Component Specifications

### A. Persistent Sidebar (Left Panel)

* **Container:** `width: 320px`, `height: 100vh`, `bg: bg-subtle`, `border-right: 1px solid border-dim`.
* **File Uploader (Dropzone):**
* **Size:** `width: 100%`, `height: 200px`.
* **Style:** `border: 2px dashed border-dim`, `bg-canvas`.
* **Typography:** `text-sm`, `font-weight: 500`, `text-muted`.
* **Icon:** 32x32px (Large SVG), `color: brand-500`.


* **Status Indicators:**
* **Row:** `height: 40px`, `display: flex`, `align-items: center`.
* **Tag:** `padding: 4px 8px`, `radius: 4px`, `bg-emerald-100`, `text-emerald-700` (Success).



### B. Chat Stream & Visualization (Main Panel)

* **Message Row:**
* **Layout:** `display: flex`, `gap: 16px`, `margin-bottom: 24px`.
* **Avatar:** `width: 32px`, `height: 32px`, `radius: 4px` (Squircle).


* **Bubble (User - Command):**
* **Background:** `brand-600` (#4F46E5).
* **Text:** `#FFFFFF`.
* **Radius:** `8px` (Professional Squircle).


* **Bubble (AI - Analysis):**
* **Background:** `bg-canvas` (#FFFFFF).
* **Border:** `1px solid border-dim`.
* **Text:** `text-body`.
* **Shadow:** `shadow-card`.


* **Chart Area (Plotly/Altair):**
* **Container:** `width: 100%`, `min-height: 400px`, `bg-canvas`.
* **Grid Lines:** `border-dim` (Very subtle).
* **Actions:** 우측 상단 'Download PNG', 'Zoom' 툴바 상시 노출.



### C. Professional Input Area (Sticky Bottom)

* **Container:**
* **Width:** `max-width: 900px` (중앙 정렬).
* **Margin:** `0 auto 40px auto`.
* **Background:** `rgba(255, 255, 255, 0.9)`.
* **Backdrop:** `backdrop-blur-md`.
* **Border:** `1px solid border-medium`.
* **Radius:** `12px`.
* **Shadow:** `0 8px 30px rgba(15, 23, 42, 0.08)` (Slate Shadow).


* **Textarea:**
* **Min-height:** `56px`.
* **Font:** `text-base` (15px), `text-body`.
* **Padding:** `16px`.
* **Resize:** `none`.


* **Helper Text:** 우측 하단 "Press ⌘ + Enter to send" (`text-xs`, `text-subtle`).

---

## 4. Interaction & State Definition (Mouse & Keyboard)

**Hover States (Mouse)**

* **Sidebar Items:** `bg-white` (Cards), `border-brand-100`, `cursor: pointer`.
* **Buttons:**
* **Hover:** `bg-brand-700`, `transform: translateY(-1px)`.
* **Active:** `bg-brand-700`, `transform: translateY(0)`.



**Focus States (Keyboard Accessibility)**

* **Global Focus Ring:** `outline: 2px solid brand-500 (#6366F1)`, `outline-offset: 2px`.
* **Input Field:**
* **Focus:** `border-color: brand-500`, `box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.15)` (Indigo Glow).



**Shortcuts (Hotkeys)**

* **Send:** `Cmd + Enter` (Mac) / `Ctrl + Enter` (Win).
* **Clear Chat:** `Cmd + Shift + L`.
* **Focus Input:** `/` (Slash key).

**Loading State (Skeleton)**

* **Chart Loading:** 스피너 대신 직사각형 스켈레톤 UI (`bg-slate-100` + `shimmer effect`) 사용하여 영역 확보.

---

## 5. Implementation Note

* **CSS Variables Injection:** Streamlit의 `st.markdown`을 통해 아래 루트 변수를 우선 적용하십시오.

```css
:root {
    /* Brand - Indigo */
    --brand-50: #EEF2FF;
    --brand-500: #6366F1;
    --brand-600: #4F46E5;
    
    /* Neural - Slate */
    --bg-canvas: #FFFFFF;
    --bg-subtle: #F8FAFC;
    --border-dim: #E2E8F0;
    --border-medium: #CBD5E1;
    
    /* Text */
    --text-heading: #0F172A;
    --text-body: #334155;
}

```

* **Grid System:** CSS Grid 활용 (`grid-template-columns: 320px 1fr`)하여 사이드바 고정.
* **Chart Config:** Plotly 설정 시 `config={'displayModeBar': True}` 활성화. Chart Color는 `viz-primary`(#6366F1)를 기본값으로 설정.
* **Streamlit Layout Hack:** `st.set_page_config(layout="wide")` 적용 및 `.stApp { background-color: var(--bg-subtle); }` 오버라이드.