from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path

from PySide6.QtCore import QLockFile, QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket


def application_instance_key(home: Path | None = None) -> str:
    """Return a stable, per-user key for the desktop application."""
    user_home = (home or Path.home()).resolve()
    user_key = hashlib.sha256(str(user_home).encode()).hexdigest()[:12]
    return f"pc-diagnostic-{user_key}"


class SingleInstanceGuard(QObject):
    """Own the application lock and forward subsequent launches to this process."""

    activation_requested = Signal()

    def __init__(self, key: str, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.key = key
        lock_path = Path(tempfile.gettempdir()) / f"{key}.lock"
        self._lock = QLockFile(str(lock_path))
        self._server = QLocalServer(self)
        self._server.newConnection.connect(self._receive_connections)
        self._acquired = False

    def acquire(self) -> bool:
        """Return true only for the process that owns the application instance."""
        if self._acquired:
            return True

        if not self._lock.tryLock(0):
            self._notify_running_instance()
            return False

        # A crashed process can leave the local-server socket behind even after
        # QLockFile has established that its lock is stale.
        QLocalServer.removeServer(self.key)
        if not self._server.listen(self.key):
            self._lock.unlock()
            return False

        self._acquired = True
        return True

    def close(self) -> None:
        if self._server.isListening():
            self._server.close()
            QLocalServer.removeServer(self.key)
        if self._acquired:
            self._lock.unlock()
            self._acquired = False

    def _notify_running_instance(self) -> None:
        socket = QLocalSocket(self)
        socket.connectToServer(self.key)
        if socket.waitForConnected(500):
            socket.write(b"activate\n")
            socket.waitForBytesWritten(500)
            socket.disconnectFromServer()

    def _receive_connections(self) -> None:
        while self._server.hasPendingConnections():
            socket = self._server.nextPendingConnection()
            socket.readyRead.connect(
                lambda connection=socket: self._read_message(connection)
            )
            socket.disconnected.connect(socket.deleteLater)
            if socket.bytesAvailable():
                self._read_message(socket)

    def _read_message(self, socket: QLocalSocket) -> None:
        if b"activate" in socket.readAll().data():
            self.activation_requested.emit()


__all__ = ["SingleInstanceGuard", "application_instance_key"]
