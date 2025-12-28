"""Inject global CSS tokens based on the design system."""

from __future__ import annotations

import streamlit as st

CSS = """
<style>
:root {
    --brand-50: #EEF2FF;
    --brand-100: #E0E7FF;
    --brand-500: #6366F1;
    --brand-600: #4F46E5;
    --brand-700: #4338CA;
    --bg-canvas: #FFFFFF;
    --bg-subtle: #F8FAFC;
    --border-dim: #E2E8F0;
    --border-medium: #CBD5E1;
    --text-heading: #0F172A;
    --text-body: #334155;
    --text-subtle: #94A3B8;
}

.stApp {
    background-color: var(--bg-subtle);
    color: var(--text-body);
}

.stMarkdown, .stMarkdown p, .stMarkdown span, .stText, .stCaption, .stCaption span, .stCaption p {
    color: var(--text-body) !important;
}

.stMarkdown strong, .stMarkdown b, h1, h2, h3, h4, h5, h6 {
    color: var(--text-heading) !important;
}

.stAlert, .stAlert p, .stAlert span {
    color: var(--text-body) !important;
}

.stButton > button {
    border-radius: 12px;
    background-color: #0F172A;
    color: #FFFFFF !important;
    border: 1px solid var(--border-dim);
}

.layout-grid {
    display: grid;
    grid-template-columns: 320px 1fr;
    gap: 32px;
    max-width: 1200px;
    margin: 0 auto;
    padding: 40px 60px;
}

.sidebar-card, .chat-card {
    background-color: var(--bg-canvas);
    border: 1px solid var(--border-dim);
    border-radius: 16px;
    box-shadow: 0 8px 30px rgba(15, 23, 42, 0.08);
    padding: 24px;
}

.chat-bubble-user {
    background-color: var(--brand-600);
    color: white;
    padding: 16px;
    border-radius: 12px;
}

.chat-bubble-ai {
    background-color: var(--bg-canvas);
    border: 1px solid var(--border-dim);
    padding: 16px;
    border-radius: 12px;
    box-shadow: 0 8px 30px rgba(15, 23, 42, 0.08);
}

.chat-bubble-ai-streaming .streaming-row {
    display: flex;
    align-items: flex-start;
    gap: 10px;
}

.chat-bubble-ai-streaming .streaming-text {
    white-space: pre-wrap;
    word-break: break-word;
    flex: 1;
}

.typing-indicator {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding-top: 2px;
}

.spinner-donut {
    width: 16px;
    height: 16px;
    border-radius: 50%;
    border: 2px solid var(--border-medium);
    border-top-color: var(--brand-600);
    animation: spinnerDonut 0.8s linear infinite;
}

@keyframes spinnerDonut {
    to { transform: rotate(360deg); }
}

.sticky-input {
    position: sticky;
    bottom: 24px;
    z-index: 10;
    background: rgba(255, 255, 255, 0.9);
    border: 1px solid var(--border-medium);
    border-radius: 12px;
    padding: 16px;
    box-shadow: 0 8px 30px rgba(15, 23, 42, 0.08);
    backdrop-filter: blur(8px);
}

.helper-text {
    text-align: right;
    font-size: 12px;
    color: var(--text-subtle);
    margin-top: 8px;
}
</style>
"""


def inject_design_tokens() -> None:
    st.markdown(CSS, unsafe_allow_html=True)



