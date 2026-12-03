from flask import Flask

app = Flask(__name__)

# ruleid: vincitasks-flask-debug-true
app.run(host="127.0.0.1", port=8000, debug=True)

# ok: vincitasks-flask-debug-true
app.run(host="127.0.0.1", port=8000)

# ok: vincitasks-flask-debug-true
app.run(host="127.0.0.1", port=8000, debug=False)
