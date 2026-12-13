from typing import Callable, Iterable, Optional
from PySide6.QtWidgets import QWidget, QGridLayout, QLabel
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QParallelAnimationGroup
from app.models.character import Character
from views.widgets.character_card import CharacterCardWidget
from views.widgets.empty_slot_widget import EmptySlotWidget


class ActivePartyDashboardGrid(QWidget):
    """3x3 tactical grid managing card placement, drops, and 275ms sliding animations."""

    def __init__(
        self,
        *,
        on_swap_positions: Callable[[str, str], None],
        on_move_to_slot: Callable[[str, int, int], None],
        on_inspect_character: Callable[[str], None],
        on_add_item: Callable[[str], None],
        on_charm_broken: Callable[[str], None],
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._on_swap_positions = on_swap_positions
        self._on_move_to_slot = on_move_to_slot
        self._on_inspect_character = on_inspect_character
        self._on_add_item = on_add_item
        self._on_charm_broken = on_charm_broken

        self.setAcceptDrops(True)
        self.grid = QGridLayout(self)
        self.grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self._active_animation: Optional[QPropertyAnimation | QParallelAnimationGroup] = None

    def populate(self, active_characters: Iterable[Character]) -> None:
        while self.grid.count():
            item = self.grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        occupied_slots = {}
        for char in active_characters:
            if 0 <= char.combat_row < 3 and 0 <= char.combat_col < 3:
                key = (char.combat_row, char.combat_col)
                if key not in occupied_slots:
                    occupied_slots[key] = char

        for row in range(3):
            for col in range(3):
                char = occupied_slots.get((row, col))
                if char is not None:
                    card = CharacterCardWidget(char)
                    card.inspect_requested.connect(self._on_inspect_character)
                    card.add_item_requested.connect(self._on_add_item)
                    card.charm_broken_requested.connect(self._on_charm_broken)
                    self.grid.addWidget(card, row, col)
                else:
                    self.grid.addWidget(EmptySlotWidget(row, col), row, col)

        self.grid.setRowStretch(3, 1)
        self.grid.setColumnStretch(3, 1)

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasText():
            event.acceptProposedAction()

    def dragMoveEvent(self, event) -> None:
        if event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        source_name = event.mimeData().text()
        pos = event.position().toPoint()

        source_widget: Optional[CharacterCardWidget] = None
        target_widget: Optional[QWidget] = None
        target_row, target_col = -1, -1

        for row in range(3):
            for col in range(3):
                item = self.grid.itemAtPosition(row, col)
                if not item or not item.widget():
                    continue
                widget = item.widget()
                if isinstance(widget, CharacterCardWidget) and widget.character.name == source_name:
                    source_widget = widget

                widget_pos = widget.mapFrom(self, pos)
                if widget.rect().contains(widget_pos):
                    target_widget = widget
                    target_row, target_col = row, col

        if not source_widget or not target_widget:
            event.ignore()
            return

        target_name = target_widget.character.name if isinstance(target_widget, CharacterCardWidget) else None
        if source_name == target_name:
            event.ignore()
            return

        if isinstance(target_widget, CharacterCardWidget):
            start_a, end_a = source_widget.pos(), target_widget.pos()
            start_b, end_b = target_widget.pos(), source_widget.pos()

            overlay_a = QLabel(self)
            overlay_a.setPixmap(source_widget.grab())
            overlay_a.setGeometry(start_a.x(), start_a.y(), source_widget.width(), source_widget.height())
            overlay_a.show()

            overlay_b = QLabel(self)
            overlay_b.setPixmap(target_widget.grab())
            overlay_b.setGeometry(start_b.x(), start_b.y(), target_widget.width(), target_widget.height())
            overlay_b.show()

            source_widget.hide()
            target_widget.hide()

            anim_a = QPropertyAnimation(overlay_a, b"pos", self)
            anim_a.setDuration(275)
            anim_a.setStartValue(start_a)
            anim_a.setEndValue(end_a)
            anim_a.setEasingCurve(QEasingCurve.OutCubic)

            anim_b = QPropertyAnimation(overlay_b, b"pos", self)
            anim_b.setDuration(275)
            anim_b.setStartValue(start_b)
            anim_b.setEndValue(end_b)
            anim_b.setEasingCurve(QEasingCurve.OutCubic)

            group = QParallelAnimationGroup(self)
            group.addAnimation(anim_a)
            group.addAnimation(anim_b)
            self._active_animation = group

            def on_swap_finished():
                overlay_a.deleteLater()
                overlay_b.deleteLater()
                self._active_animation = None
                self._on_swap_positions(source_name, target_name)

            group.finished.connect(on_swap_finished)
            group.start()

        elif isinstance(target_widget, EmptySlotWidget):
            start_pos = source_widget.pos()
            end_pos = target_widget.pos()

            overlay = QLabel(self)
            overlay.setPixmap(source_widget.grab())
            overlay.setGeometry(start_pos.x(), start_pos.y(), source_widget.width(), source_widget.height())
            overlay.show()

            source_widget.hide()

            anim = QPropertyAnimation(overlay, b"pos", self)
            anim.setDuration(275)
            anim.setStartValue(start_pos)
            anim.setEndValue(end_pos)
            anim.setEasingCurve(QEasingCurve.OutCubic)
            self._active_animation = anim

            def on_move_finished():
                overlay.deleteLater()
                self._active_animation = None
                self._on_move_to_slot(source_name, target_row, target_col)

            anim.finished.connect(on_move_finished)
            anim.start()

        event.acceptProposedAction()