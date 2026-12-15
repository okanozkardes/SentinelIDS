"""Local-only health and live Streamlit protocol probe. No browser or upload."""

from http.client import HTTPConnection
from time import monotonic


def check(ok, label):
    if not ok:
        raise RuntimeError(label)


def live():
    from streamlit.proto.BackMsg_pb2 import BackMsg
    from streamlit.proto.ForwardMsg_pb2 import ForwardMsg
    from websockets.sync.client import connect

    for path in ("/_stcore/health", "/"):
        con = HTTPConnection("127.0.0.1", 8501, timeout=5)
        try:
            con.request("GET", path)
            res = con.getresponse()
            body = res.read(1024 * 128)
            check(
                res.status == 200
                and (
                    body.strip() == b"ok" if path != "/" else b"<html" in body.lower()
                ),
                "host UI",
            )
        finally:
            con.close()
    with connect(
        "ws://127.0.0.1:8501/_stcore/stream",
        origin="http://127.0.0.1:8501",
        subprotocols=["streamlit"],
        proxy=None,
        open_timeout=5,
        close_timeout=3,
    ) as ws:
        radio = None
        for view in ("Dashboard", "Analysis"):
            msg = BackMsg()
            msg.rerun_script.query_string = ""
            if view == "Analysis":
                state = msg.rerun_script.widget_states.widgets.add()
                state.id = radio.id
                state.string_value = "Analysis"
            ws.send(msg.SerializeToString())
            deadline = monotonic() + 45
            alerts = []
            disabled = False
            for _ in range(160):
                packet = ForwardMsg.FromString(
                    ws.recv(timeout=max(0, deadline - monotonic()))
                )
                if packet.HasField("script_finished"):
                    check(packet.script_finished == 0, "script execution")
                    break
                element = packet.delta.new_element
                check(
                    not any(
                        element.HasField(k)
                        for k in ("download_button", "exception", "table", "dataframe")
                    ),
                    "unsafe UI",
                )
                if element.HasField("radio"):
                    radio = element.radio
                if element.HasField("alert"):
                    alerts.append(element.alert.body)
                if element.button.label == "Run analysis":
                    disabled = element.button.disabled
            else:
                raise RuntimeError("script incomplete")
            check(
                radio
                and list(radio.options)
                == [
                    "Dashboard",
                    "Analysis",
                    "Alerts",
                    "Explain AI",
                    "Benchmark",
                    "About",
                ],
                "navigation",
            )
            check(
                any("Production loading disabled" in a for a in alerts),
                "production notice",
            )
            if view == "Analysis":
                check(
                    disabled and "No predictions to display." in alerts,
                    "blocked Analysis",
                )
    print("B33_LIVE health HTTP WebSocket Dashboard Analysis blocked")
