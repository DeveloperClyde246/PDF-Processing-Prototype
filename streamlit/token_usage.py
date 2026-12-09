import streamlit as st


def show_token_usage(usage_by_page, unavailable_message):
    reported = [usage for usage in usage_by_page if usage]
    if not reported:
        st.caption(unavailable_message)
        return

    metrics = (
        ("input_tokens", "Input tokens"),
        ("output_tokens", "Output tokens"),
        ("total_tokens", "Total tokens"),
    )
    for column, (key, label) in zip(st.columns(3), metrics):
        values = [usage[key] for usage in reported if key in usage]
        column.metric(label, f"{sum(values):,}" if values else "Unavailable")

    if len(reported) < len(usage_by_page):
        st.caption(f"Token usage covers {len(reported)} of {len(usage_by_page)} pages.")
    with st.expander("Token usage by page"):
        st.json({page: usage or "Unavailable" for page, usage in enumerate(usage_by_page, 1)})
