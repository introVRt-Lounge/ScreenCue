"""Tonight ordered movie list editor (manual metadata; TMDB hooks later)."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from duration_widgets import make_hm_edit, minutes_to_qtime, qtime_to_minutes
from lineup import MovieEntry, TonightLineup


class TonightLineupWidget(QWidget):
    changed = Signal()

    def __init__(self, parent=None, api_key_provider=None):
        super().__init__(parent)
        self._lineup = TonightLineup()
        self._loading = False
        self._api_key_provider = api_key_provider

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        tip = QLabel("Tonight's films in order. Runtime drives announce-before-end and logo counts.")
        tip.setObjectName("Muted")
        tip.setWordWrap(True)
        root.addWidget(tip)

        self.list = QListWidget()
        self.list.setAccessibleName("Tonight movie lineup")
        self.list.currentRowChanged.connect(self._load_selected_into_editor)
        root.addWidget(self.list)

        editor = QVBoxLayout()
        title_row = QHBoxLayout()
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Movie title")
        self.title_edit.setAccessibleName("Selected movie title")
        title_row.addWidget(self.title_edit, stretch=1)
        self.year_edit = QLineEdit()
        self.year_edit.setPlaceholderText("Year")
        self.year_edit.setFixedWidth(64)
        self.year_edit.setAccessibleName("Selected movie year")
        title_row.addWidget(self.year_edit)
        editor.addLayout(title_row)

        runtime_row = QHBoxLayout()
        runtime_row.addWidget(QLabel("Runtime"))
        self.runtime_edit = make_hm_edit(0)
        self.runtime_edit.setAccessibleName("Selected movie runtime")
        runtime_row.addWidget(self.runtime_edit)
        self.source_label = QLabel("")
        self.source_label.setObjectName("Muted")
        runtime_row.addWidget(self.source_label, stretch=1)
        editor.addLayout(runtime_row)
        root.addLayout(editor)

        buttons = QHBoxLayout()
        self.add_button = QPushButton("Add")
        self.search_button = QPushButton("Search TMDB")
        self.search_button.setToolTip("Requires a TMDB API key on the Config page.")
        self.remove_button = QPushButton("Remove")
        self.up_button = QPushButton("Up")
        self.down_button = QPushButton("Down")
        for button in (
            self.add_button,
            self.search_button,
            self.remove_button,
            self.up_button,
            self.down_button,
        ):
            buttons.addWidget(button)
        root.addLayout(buttons)

        self.add_button.clicked.connect(self._add_blank)
        self.search_button.clicked.connect(self._search_tmdb)
        self.remove_button.clicked.connect(self._remove_selected)
        self.up_button.clicked.connect(lambda: self._nudge(-1))
        self.down_button.clicked.connect(lambda: self._nudge(1))
        self.title_edit.editingFinished.connect(self._apply_editor)
        self.year_edit.editingFinished.connect(self._apply_editor)
        self.runtime_edit.timeChanged.connect(lambda *_: self._apply_editor())

    def lineup(self) -> TonightLineup:
        return self._lineup

    def set_lineup(self, night: TonightLineup) -> None:
        self._lineup = night
        self._reload_list(select=0 if night.movies else -1)

    def set_runtime_read_only(self, read_only: bool) -> None:
        self.runtime_edit.setEnabled(not read_only)
        if read_only:
            self.source_label.setText("from API")
        elif self._selected_movie() and self._selected_movie().source == "tmdb":
            self.source_label.setText("from TMDB")
        else:
            self.source_label.setText("manual")

    def _selected_row(self) -> int:
        return self.list.currentRow()

    def _selected_movie(self) -> MovieEntry | None:
        row = self._selected_row()
        if 0 <= row < len(self._lineup.movies):
            return self._lineup.movies[row]
        return None

    def _reload_list(self, select: int | None = None) -> None:
        self._loading = True
        current = self._selected_row() if select is None else select
        self.list.clear()
        for movie in self._lineup.movies:
            runtime = f" · {movie.runtime_minutes}m" if movie.runtime_minutes else ""
            year = f" ({movie.year})" if movie.year else ""
            self.list.addItem(QListWidgetItem(f"{movie.title or '(untitled)'}{year}{runtime}"))
        if self._lineup.movies:
            self.list.setCurrentRow(max(0, min(current, len(self._lineup.movies) - 1)))
        else:
            self._clear_editor()
        self._loading = False
        self._load_selected_into_editor(self.list.currentRow())
        self.changed.emit()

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
            return
        self._loading = True
        self.title_edit.setText(movie.title)
        self.year_edit.setText("" if movie.year is None else str(movie.year))
        self.runtime_edit.setTime(minutes_to_qtime(movie.runtime_minutes or 0))
        from_api = movie.source in ("tmdb", "api")
        self.runtime_edit.setEnabled(not from_api)
        self.source_label.setText("from TMDB" if movie.source == "tmdb" else ("from API" if movie.source == "api" else "manual"))
        self._loading = False

    def _apply_editor(self) -> None:
        if self._loading:
            return
        row = self._selected_row()
        if not (0 <= row < len(self._lineup.movies)):
            return
        movie = self._lineup.movies[row]
        movie.title = self.title_edit.text().strip()
        year_text = self.year_edit.text().strip()
        movie.year = int(year_text) if year_text.isdigit() else None
        if movie.source == "manual":
            minutes = qtime_to_minutes(self.runtime_edit.time())
            movie.runtime_minutes = minutes or None
        self._reload_list(select=row)

    def _add_blank(self) -> None:
        self._lineup.add(MovieEntry(title="New movie", source="manual"))
        self._reload_list(select=len(self._lineup.movies) - 1)
        self.title_edit.setFocus()
        self.title_edit.selectAll()

    def _remove_selected(self) -> None:
        row = self._selected_row()
        if row < 0:
            return
        self._lineup.remove(row)
        self._reload_list(select=min(row, len(self._lineup.movies) - 1))

    def _nudge(self, delta: int) -> None:
        row = self._selected_row()
        target = row + delta
        if row < 0 or not (0 <= target < len(self._lineup.movies)):
            return
        self._lineup.move(row, target)
        self._reload_list(select=target)

    def _search_tmdb(self) -> None:
        import tmdb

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
        search_btn = QPushButton("Search")
        search_btn.clicked.connect(run_search)
        layout.insertWidget(1, search_btn)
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
        selected = self._selected_row()
        if selected < 0:
            self._lineup.add(entry)
            self._reload_list(select=len(self._lineup.movies) - 1)
        else:
            self._lineup.movies[selected] = entry
            self._reload_list(select=selected)
