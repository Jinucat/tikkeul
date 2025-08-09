import eventlet
eventlet.monkey_patch()

from app import create_app, socketio

app = create_app()

def run_dev():
    socketio.run(app, host="0.0.0.0", port=5000, debug=True)

if __name__ == '__main__':
    run_dev()

