"""Streamlit web interface for the Research Paper Discovery Assistant."""
import streamlit as st
from pathlib import Path

from rpda.agent import Assistant
from rpda.ingest import IngestError

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "data" / "permitted.json"
PAPERS = ROOT / "data" / "papers"


@st.cache_resource
def load_assistant() -> Assistant:
    """Load and index papers once, then reuse across requests."""
    return Assistant(MANIFEST, PAPERS)


def main() -> None:
    st.set_page_config(
        page_title="Research Paper Discovery Assistant",
        page_icon="📚",
        layout="centered",
    )

    st.title("📚 Research Paper Discovery Assistant")
    st.caption(
        "Ask questions about the indexed research papers. "
        "Every answer is grounded in evidence with citations."
    )

    # --- Load the assistant ------------------------------------------------
    try:
        bot = load_assistant()
    except IngestError as exc:
        st.error(f"Failed to load papers: {exc}")
        return

    # --- Sidebar: indexed papers and stats ---------------------------------
    with st.sidebar:
        st.header("Indexed Papers")
        stats = bot.ingest_stats
        st.metric("Papers", stats.loaded)
        st.metric("Chunks", stats.total_chunks)
        st.metric("Avg chunk length", f"{stats.avg_chunk_length:.0f} chars")
        st.divider()
        for p in sorted(bot.papers, key=lambda p: p.year):
            st.markdown(
                f"**{p.paper_id}**: {p.title}  \n"
                f"*{p.authors}, {p.year}* — cited by {bot.counts[p.paper_id]}"
            )
        st.divider()
        st.markdown(
            "**Commands you can try:**\n"
            "- Ask a research question\n"
            "- `Find papers on ...`\n"
            "- `What are its limitations?` (follow-up)\n"
            "- `Summarize paper 1`\n"
            "- `Save 1 to my reading list`\n"
            "- `Show reading list`\n"
            "- `What research gaps exist in ...?`\n"
            "- `List papers`\n"
            "- `reset`"
        )

    # --- Chat history in session state -------------------------------------
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Display previous messages
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # --- Chat input --------------------------------------------------------
    if prompt := st.chat_input("Ask a research question..."):
        # Show user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Get assistant reply
        reply = bot.handle(prompt)

        # Show assistant reply
        with st.chat_message("assistant"):
            st.markdown(reply.text)
            if reply.trace:
                with st.expander("🔍 Trace details"):
                    st.json(reply.trace)

        st.session_state.messages.append({"role": "assistant", "content": reply.text})


if __name__ == "__main__":
    main()
