from streamlit.testing.v1 import AppTest


def test_page_opens_counts_and_reads_values():
    app = AppTest.from_file("../streamlit_app.py", default_timeout=30)
    app.query_params["record_id"] = "123"
    app.run()
    app.switch_page("tools/embed_test.py").run()
    app.button[0].click().run()
    assert not app.exception
    assert app.metric[0].value == "1"
    assert "123" in str(app.table[0].value)
