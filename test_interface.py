"""Smoke test Streamlit; run from project root: python test_interface.py."""
from pathlib import Path
from streamlit.testing.v1 import AppTest

at = AppTest.from_file(str(Path(__file__).parent / 'app.py'), default_timeout=60).run()
assert not at.exception, [e.value for e in at.exception]
assert not at.error, [e.value for e in at.error]
for button in at.button:
    if button.label == 'Simuler les postes':
        button.click()
        break
at.run()
assert not at.exception, [e.value for e in at.exception]
assert 'rade_result' in at.session_state
print('Interface et simulation : OK')
