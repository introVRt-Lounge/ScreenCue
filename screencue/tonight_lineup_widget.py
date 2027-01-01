"""Compact Tonight film list: drag to reorder, inline edit, no button strip."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .duration_widgets import make_hm_edit, minutes_to_qtime, qtime_to_minutes
from .lineup import ActivityEntry, LineupEntry, MovieEntry, TonightLineup


class TonightLineupWidget(QWidget):
    changed = Signal()

    def __init__(self, parent=None, api_key_provider=None, plex_config_provider=None):
        super().__init__(parent)
        self._lineup = TonightLineup()
        self._loading = False
        self._api_key_provider = api_key_provider
        self._plex_config_provider = plex_config_provider

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)

        self.list = QListWidget()
        self.list.setAccessibleName("Tonight movie lineup")
        self.list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.list.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.list.setAlternatingRowColors(False)
        self.list.setUniformItemSizes(True)
        # Sized for the common case (1-2 films); scroll if someone queues a marathon.
        self.list.setMaximumHeight(72)
        self.list.setMinimumHeight(36)
        self.list.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.list.setToolTip("Drag films to reorder. Select a row to edit.")
        self.list.currentRowChanged.connect(self._load_selected_into_editor)
        self.list.model().rowsMoved.connect(self._on_rows_moved)
        root.addWidget(self.list)

        # Single compact editor for the selected film (not a second full form).
        edit = QHBoxLayout()
        edit.setSpacing(6)
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Title")
        self.title_edit.setAccessibleName("Selected movie title")
        edit.addWidget(self.title_edit, stretch=1)
        self.year_edit = QLineEdit()
        self.year_edit.setPlaceholderText("Year")
        self.year_edit.setFixedWidth(52)
        self.year_edit.setAccessibleName("Selected movie year")
        edit.addWidget(self.year_edit)
        self.runtime_edit = make_hm_edit(0)
        self.runtime_edit.setAccessibleName("Selected movie runtime")
        self.runtime_edit.setToolTip("Runtime")
        edit.addWidget(self.runtime_edit)
        self.source_label = QLabel("")
        self.source_label.setObjectName("Muted")
        self.source_label.setMinimumWidth(56)
        edit.addWidget(self.source_label)
        self.search_button = QPushButton("TMDB")
        self.search_button.setToolTip("Search The Movie Database (needs Config API key)")
        self.search_button.setFixedWidth(56)
        edit.addWidget(self.search_button)
        self.plex_search_button = QPushButton("Plex")
        self.plex_search_button.setToolTip(
            "Search your optional Plex library (Config URL + token). Uses file duration."
        )
        self.plex_search_button.setFixedWidth(48)
        edit.addWidget(self.plex_search_button)
        self.remove_button = QPushButton("×")
        self.remove_button.setToolTip("Remove selected film")
        self.remove_button.setFixedWidth(28)
        self.remove_button.setAccessibleName("Remove selected film")
        edit.addWidget(self.remove_button)
        root.addLayout(edit)

        footer = QHBoxLayout()
        self.add_button = QPushButton("+ Add film")
        self.add_button.setFlat(True)
        self.add_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_button.setToolTip("Rare: most nights are one or two films")
        footer.addWidget(self.add_button)
        self.add_activity_button = QPushButton("+ Add activity")
        self.add_activity_button.setFlat(True)
        self.add_activity_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_activity_button.setToolTip(
            "A non-movie item (games, Q&A, etc.) - shown in UP NEXT when it's next."
        )
        footer.addWidget(self.add_activity_button)
        self.plex_now_button = QPushButton("Plex now")
        self.plex_now_button.setFlat(True)
        self.plex_now_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.plex_now_button.setToolTip(
            "Import a movie that is currently playing on your Plex server into Tonight. "
            "Operator click only - does not Start the house clock, and has nothing to do with Bigscreen."
        )
        footer.addWidget(self.plex_now_button)
        footer.addStretch(1)
        hint = QLabel("Drag to reorder")
        hint.setObjectName("Muted")
        footer.addWidget(hint)
        root.addLayout(footer)

        self.add_button.clicked.connect(self._add_blank)
        self.add_activity_button.clicked.connect(self._add_blank_activity)
        self.search_button.clicked.connect(self._search_tmdb)
        self.plex_search_button.clicked.connect(self._search_plex)
        self.plex_now_button.clicked.connect(self._import_plex_now)
        self.remove_button.clicked.connect(self._remove_selected)
        self.title_edit.editingFinished.connect(self._apply_editor)
        self.year_edit.editingFinished.connect(self._apply_editor)
        self.runtime_edit.timeChanged.connect(lambda *_: self._apply_editor())
        self._set_editor_enabled(False)

    def lineup(self) -> TonightLineup:
        return self._lineup

    def set_lineup(self, night: TonightLineup) -> None:
        self._lineup = night
        self._reload_list(select=0 if night.movies else -1)

    def _set_editor_enabled(self, enabled: bool) -> None:
        for widget in (
            self.title_edit,
            self.year_edit,
            self.runtime_edit,
            self.search_button,
            self.plex_search_button,
            self.remove_button,
        ):
            widget.setEnabled(enabled)

    def _selected_row(self) -> int:
        return self.list.currentRow()

    def _selected_movie(self) -> LineupEntry | None:
        row = self._selected_row()
        if 0 <= row < len(self._lineup.movies):
            return self._lineup.movies[row]
        return None

    def _item_label(self, movie: LineupEntry) -> str:
        runtime = f" · {movie.runtime_minutes}m" if movie.runtime_minutes else ""
        if isinstance(movie, ActivityEntry):
            return f"{movie.title or '(untitled)'} · Activity{runtime}"
        year = f" ({movie.year})" if movie.year else ""
        return f"{movie.title or '(untitled)'}{year}{runtime}"

    def _reload_list(self, select: int | None = None) -> None:
        self._loading = True
        current = self._selected_row() if select is None else select
        self.list.blockSignals(True)
        self.list.clear()
        for movie in self._lineup.movies:
            item = QListWidgetItem(self._item_label(movie))
            item.setData(Qt.ItemDataRole.UserRole, movie)
            self.list.addItem(item)
        self.list.blockSignals(False)
        if self._lineup.movies:
            row = max(0, min(current, len(self._lineup.movies) - 1))
            self.list.setCurrentRow(row)
            self._set_editor_enabled(True)
        else:
            self._clear_editor()
            self._set_editor_enabled(False)
        self._loading = False
        self._load_selected_into_editor(self.list.currentRow())
        self.changed.emit()

    def _sync_order_from_list(self) -> None:
        movies: list[LineupEntry] = []
        for index in range(self.list.count()):
            movie = self.list.item(index).data(Qt.ItemDataRole.UserRole)
            if isinstance(movie, (MovieEntry, ActivityEntry)):
                movies.append(movie)
        if movies != self._lineup.movies:
            self._lineup.movies = movies
            self.changed.emit()

    def _on_rows_moved(self, *_args) -> None:
        if self._loading:
            return
        self._sync_order_from_list()
        # Refresh labels after drag so selection still edits the right entry.
        self._load_selected_into_editor(self.list.currentRow())

    def _clear_editor(self) -> None:
        self._loading = True
        self.title_edit.clear()
        self.year_edit.clear()
        self.runtime_edit.setTime(minutes_to_qtime(0))
        self.source_label.setText("")
        self.runtime_edit.setEnabled(True)
        self._loading = False

    def _load_selected_into_editor(self, row: int) -> None:
        if self._loading:
            return
        movie = self._selected_movie()
        if movie is None:
            self._clear_editor()
            self._set_editor_enabled(False)
            return
        is_movie = isinstance(movie, MovieEntry)
        self._set_editor_enabled(True)
        self.year_edit.setEnabled(is_movie)
        self.search_button.setEnabled(is_movie)
        self.plex_search_button.setEnabled(is_movie)
        self._loading = True
        self.title_edit.setText(movie.title)
        self.year_edit.setText("" if not is_movie or movie.year is None else str(movie.year))
        self.runtime_edit.setTime(minutes_to_qtime(movie.runtime_minutes or 0))
        from_api = movie.source in ("tmdb", "api", "plex")
        self.runtime_edit.setEnabled(not from_api)
        self.source_label.setText(
            {
                "tmdb": "TMDB",
                "api": "API",
                "plex": "Plex",
            }.get(movie.source, "" if is_movie else "Activity")
        )
        self._loading = False

    def _apply_editor(self) -> None:
        if self._loading:
            return
        row = self._selected_row()
        if not (0 <= row < len(self._lineup.movies)):
            return
        movie = self._lineup.movies[row]
        movie.title = self.title_edit.text().strip()
        if isinstance(movie, MovieEntry):
            year_text = self.year_edit.text().strip()
            movie.year = int(year_text) if year_text.isdigit() else None
        if movie.source == "manual":
            minutes = qtime_to_minutes(self.runtime_edit.time())
            movie.runtime_minutes = minutes or None
        item = self.list.item(row)
        if item is not None:
            item.setText(self._item_label(movie))
            item.setData(Qt.ItemDataRole.UserRole, movie)
        self.changed.emit()

    def _add_blank(self) -> None:
        self._lineup.add(MovieEntry(title="New film", source="manual"))
        self._reload_list(select=len(self._lineup.movies) - 1)
        self.title_edit.setFocus()
        self.title_edit.selectAll()

    def _add_blank_activity(self) -> None:
        self._lineup.add(ActivityEntry(title="New activity", source="manual"))
        self._reload_list(select=len(self._lineup.movies) - 1)
        self.title_edit.setFocus()
        self.title_edit.selectAll()

    def _remove_selected(self) -> None:
        row = self._selected_row()
        if row < 0:
            return
        self._lineup.remove(row)
        self._reload_list(select=min(row, len(self._lineup.movies) - 1))

    def _search_tmdb(self) -> None:
        from . import tmdb

        key = ""
        if callable(self._api_key_provider):
            key = (self._api_key_provider() or "").strip()
        if not key:
            QMessageBox.information(
                self,
                "TMDB",
                "Add a TMDB API key on the Config page first.",
            )
            return
        query = self.title_edit.text().strip() or "a"
        dialog = QDialog(self)
        dialog.setWindowTitle("Search TMDB")
        layout = QVBoxLayout(dialog)
        query_edit = QLineEdit(query)
        query_edit.setPlaceholderText("Search title")
        layout.addWidget(query_edit)
        results = QListWidget()
        layout.addWidget(results)
        search_btn = QPushButton("Search")
        layout.addWidget(search_btn)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        layout.addWidget(buttons)
        hits: list[dict] = []

        def run_search():
            nonlocal hits
            results.clear()
            try:
                hits = tmdb.search_movies(key, query_edit.text())
            except tmdb.TmdbError as err:
                QMessageBox.warning(dialog, "TMDB", str(err))
                hits = []
                return
            for hit in hits:
                year = f" ({hit['year']})" if hit.get("year") else ""
                results.addItem(f"{hit['title']}{year}")

        query_edit.returnPressed.connect(run_search)
        search_btn.clicked.connect(run_search)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        run_search()
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        row = results.currentRow()
        if row < 0 or row >= len(hits):
            return
        try:
            entry = tmdb.movie_to_entry(key, hits[row]["id"])
        except tmdb.TmdbError as err:
            QMessageBox.warning(self, "TMDB", str(err))
            return
        self._apply_entry(entry)

    def _plex_config(self) -> tuple[str, str]:
        if not callable(self._plex_config_provider):
            return "", ""
        try:
            base, token = self._plex_config_provider()
        except (TypeError, ValueError):
            return "", ""
        return str(base or ""), str(token or "")

    def _search_plex(self) -> None:
        from . import plex

        base, token = self._plex_config()
        if not plex.configured(base, token):
            QMessageBox.information(
                self,
                "Plex",
                "Optional: add Plex server URL and token on the Config page first.",
            )
            return
        query = self.title_edit.text().strip() or "a"
        dialog = QDialog(self)
        dialog.setWindowTitle("Search Plex library")
        layout = QVBoxLayout(dialog)
        query_edit = QLineEdit(query)
        query_edit.setPlaceholderText("Search title in your Plex libraries")
        layout.addWidget(query_edit)
        results = QListWidget()
        layout.addWidget(results)
        search_btn = QPushButton("Search")
        layout.addWidget(search_btn)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        layout.addWidget(buttons)
        hits: list[dict] = []

        def run_search():
            nonlocal hits
            results.clear()
            try:
                hits = plex.search_movies(base, token, query_edit.text())
            except plex.PlexError as err:
                QMessageBox.warning(dialog, "Plex", str(err))
                hits = []
                return
            for hit in hits:
                year = f" ({hit['year']})" if hit.get("year") else ""
                mins = hit.get("runtime_minutes")
                runtime = f" · {mins}m" if mins else ""
                results.addItem(f"{hit['title']}{year}{runtime}")

        query_edit.returnPressed.connect(run_search)
        search_btn.clicked.connect(run_search)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        run_search()
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        row = results.currentRow()
        if row < 0 or row >= len(hits):
            return
        try:
            entry = plex.movie_to_entry(base, token, hits[row]["rating_key"])
        except plex.PlexError as err:
            QMessageBox.warning(self, "Plex", str(err))
            return
        self._apply_entry(entry)

    def _import_plex_now(self) -> None:
        from . import plex

        base, token = self._plex_config()
        if not plex.configured(base, token):
            QMessageBox.information(
                self,
                "Plex",
                "Optional: add Plex server URL and token on the Config page first.",
            )
            return
        try:
            playing = plex.now_playing(base, token)
        except plex.PlexError as err:
            QMessageBox.warning(self, "Plex", str(err))
            return
        if not playing:
            QMessageBox.information(
                self,
                "Plex",
                "No movie sessions are playing on that Plex server right now.\n"
                "(This only sees Plex clients - not Bigscreen.)",
            )
            return
        if len(playing) == 1:
            self._apply_entry(playing[0])
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Plex now playing")
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Pick a session to import into Tonight:"))
        results = QListWidget()
        for entry in playing:
            year = f" ({entry.year})" if entry.year else ""
            mins = f" · {entry.runtime_minutes}m" if entry.runtime_minutes else ""
            results.addItem(f"{entry.title}{year}{mins}")
        results.setCurrentRow(0)
        layout.addWidget(results)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        layout.addWidget(buttons)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        row = results.currentRow()
        if 0 <= row < len(playing):
            self._apply_entry(playing[row])

    def _apply_entry(self, entry: LineupEntry) -> None:
        selected = self._selected_row()
        if selected < 0:
            self._lineup.add(entry)
            self._reload_list(select=len(self._lineup.movies) - 1)
        else:
            self._lineup.movies[selected] = entry
            self._reload_list(select=selected)
        self.changed.emit()
