"""Start AutoPublisher: background worker + control panel.
   python run.py            -> panel on http://HOST:PORT (default 127.0.0.1:8000) + worker
   python run.py poll       -> check for new videos once and exit
   python run.py status     -> print queue/platform status and exit"""
import sys

from autopub import config, db, ingest, logutil, worker


def main():
    logutil.setup()
    db.connect()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "serve"
    if cmd == "poll":
        print("added", ingest.poll_all())
        return
    if cmd == "status":
        worker.refresh_status()
        for p in config.PLATFORMS:
            print(f"{p:10s} enabled={db.get_setting('enabled_' + p)}  {db.get_setting('status_' + p)}")
        for r in db.q("SELECT state, COUNT(*) n FROM jobs GROUP BY state"):
            print(f"  {r['state']:16s} {r['n']}")
        return
    if not config.PANEL_PASSWORD:
        print("ERROR: set PANEL_PASSWORD in publisher/.env (copy .env.example)")
        sys.exit(1)
    from autopub.web import create_app
    app = create_app()
    w = worker.Worker()
    w.start()
    db.event(f"AutoPublisher started on {config.HOST}:{config.PORT}" + (" (DRY RUN)" if config.DRY_RUN else ""))
    try:
        from waitress import serve
        serve(app, host=config.HOST, port=config.PORT, threads=4)
    except ImportError:
        app.run(host=config.HOST, port=config.PORT, threaded=True)


if __name__ == "__main__":
    main()
