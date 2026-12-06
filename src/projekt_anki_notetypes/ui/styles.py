"""Ankizin UI Design System.

theme-adaptive tokens, HiDPI icon loader,
screen-aware dialog sizing (for 13" MacBooks and high-DPI Retina screens),
and reusable components used across the Onboarding Wizard, Study Hub
(Lern-Zentrale), and Maintenance Center.
"""
from __future__ import annotations

import html
from pathlib import Path
from typing import Callable, Iterable, Optional

from aqt.qt import (
    QAbstractButton,
    QApplication,
    QCheckBox,
    QDialog,
    QFrame,
    QGuiApplication,
    QScrollArea,
    QHBoxLayout,
    QLabel,
    QPixmap,
    QPushButton,
    QRadioButton,
    QSize,
    Qt,
    QVBoxLayout,
    QWidget,
    pyqtSignal,
)

RESOURCES_DIR = Path(__file__).resolve().parent.parent / "resources"

COLORS = {
    "accent": "#3B82D6",
    "accent_dim": "#2B6BB8",
    "accent_soft": "rgba(59, 130, 214, 0.13)",
    "success": "#2E9E5B",
    "success_soft": "rgba(46, 158, 91, 0.14)",
    "warning": "#D97706",
    "warning_soft": "rgba(217, 119, 6, 0.14)",
    "yield_strong": "#D97706",
    "yield_light": "#CA8A04",
    "danger": "#D64545",
    "danger_soft": "rgba(214, 69, 69, 0.14)",
    "border": "rgba(128, 128, 128, 0.24)",
    "border_medium": "rgba(128, 128, 128, 0.40)",
    "control_border": "rgba(128, 128, 128, 0.70)",  # fields, checkboxes, radios, outline buttons
    "text_disabled": "rgba(128, 128, 128, 0.65)",
    "border_accent": "rgba(59, 130, 214, 0.45)",
    "muted_bg": "rgba(128, 128, 128, 0.10)",
    "neutral": "#616161",  # "open" day tiles
    "kreuzen": "#7E57C2",  # Kreuzen day tiles
}

C = COLORS

GAP_S, GAP_M = 8, 12  # the two spacings the windows share
WINDOW_PREF_H = 620  # every window's preferred height; beyond it the body scrolls
PAD_BODY = (18, 16, 18, 16)  # margins around every window's body
FONT_SMALL, FONT_BODY = 12, 13  # px: captions and body text


def tone_span(tone: str, bold: bool = False) -> str:
    """Opening <span> for coloured status text in rich-text labels; close it with </span>."""
    weight = "font-weight:600;" if bold else ""
    return f"<span style='color:{COLORS[tone]};{weight}'>"


def _glyph(name: str) -> str:
    """Absolute path of a bundled SVG glyph, for QSS url()."""
    return (RESOURCES_DIR / "ui" / name).as_posix()


ANKIZIN_STYLE = f"""
/* One visual language. A role names the kind of widget; a dynamic property
   (tone, state) names its variant. Inputs, checkboxes, scrollbars and tooltips
   are left to Anki's own theme. */

QLabel {{ background-color: transparent; }}
QLabel[role="display"] {{ font-size: 19px; font-weight: 700; color: {C['accent']}; }}
QLabel[role="title"] {{ font-size: 16px; font-weight: 700; color: {C['accent']}; }}
QLabel[role="section"] {{ font-size: {FONT_SMALL}px; font-weight: 600; color: palette(placeholderText); }}
QLabel[role="label"] {{ font-weight: 600; }}
QLabel[role="body"] {{ font-size: {FONT_BODY}px; }}
QLabel[role="muted"] {{ font-size: {FONT_SMALL}px; color: palette(placeholderText); }}
QLabel[role="notice"] {{ padding: 10px 12px; border-radius: 8px; background-color: {C['warning_soft']}; }}
QLabel[role="info"] {{ background-color: {C['accent_soft']}; color: {C['accent']}; border-radius: 9px; font-size: {FONT_SMALL}px; font-weight: 700; }}
QLabel[role="badge"] {{ padding: 2px 8px; border-radius: 9px; font-size: {FONT_SMALL}px; font-weight: 600; }}
QLabel[role="badge"][tone="accent"] {{ background-color: {C['accent_soft']}; color: {C['accent']}; }}
QLabel[role="badge"][tone="success"] {{ background-color: {C['success_soft']}; color: {C['success']}; }}
QLabel[role="badge"][tone="warning"] {{ background-color: {C['warning_soft']}; color: {C['warning']}; }}
QLabel[role="badge"][tone="danger"] {{ background-color: {C['danger_soft']}; color: {C['danger']}; }}
QLabel[role="badge"][tone="neutral"] {{ background-color: {C['muted_bg']}; color: palette(text); }}
[role="skeleton"] {{ background-color: {C['muted_bg']}; border-radius: 7px; }}

/* Buttons: accent is the primary action; role="secondary" and role="danger" are the alternatives. */
QPushButton {{
    background-color: {C['accent']};
    color: white;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 7px 16px;
    font-weight: 600;
}}
QPushButton:hover {{ background-color: {C['accent_dim']}; }}
QPushButton:disabled {{ background-color: {C['muted_bg']}; color: {C['text_disabled']}; }}
QPushButton[role="secondary"] {{ background-color: palette(button); color: palette(button-text); border: 1px solid {C['control_border']}; }}
QPushButton[role="secondary"]:hover {{ background-color: rgba(128, 128, 128, 0.25); }}
QPushButton[role="secondary"]:disabled {{ background-color: {C['muted_bg']}; border-color: {C['border']}; color: {C['text_disabled']}; }}
QPushButton[role="danger"] {{ background-color: transparent; color: {C['danger']}; border: 1px solid {C['danger']}; }}
QPushButton[role="danger"]:hover {{ background-color: {C['danger_soft']}; }}

/* Chips: toggles for steps, categories and segmented choices. */
QPushButton[role="chip"] {{
    background-color: {C['muted_bg']};
    color: palette(text);
    border: 1px solid {C['border']};
    border-radius: 12px;
    padding: 4px 12px;
    font-size: {FONT_SMALL}px;
    font-weight: 500;
}}
QPushButton[role="chip"]:hover {{ background-color: {C['accent_soft']}; border-color: {C['accent']}; }}
QPushButton[role="chip"][state="done"] {{ background-color: {C['success_soft']}; border-color: {C['success']}; }}
QPushButton[role="chip"][state="active"] {{ background-color: {C['accent']}; border-color: {C['accent']}; color: white; font-weight: 600; }}

/* Cards and list surfaces share one frame; state="selected" marks the chosen one. */
QFrame[role="card"] {{ background-color: palette(base); border: 1px solid {C['border']}; border-radius: 10px; }}
QFrame[role="card"][state="selected"] {{ background-color: {C['accent_soft']}; border-color: {C['accent']}; }}
QTreeWidget[role="card"] {{ padding: 4px; }}
QTreeWidget[role="card"]::item {{ border: none; background: transparent; }}
QTreeWidget[role="card"]::item:hover, QTreeWidget[role="card"]::item:selected {{ background: transparent; color: palette(text); }}

QProgressBar::chunk {{ background-color: {C['accent']}; border-radius: 4px; }}

QFrame[role="vline"] {{ background-color: {C['border']}; border: none; min-width: 1px; max-width: 1px; }}
QFrame[role="hline"] {{ background-color: {C['border']}; border: none; min-height: 1px; max-height: 1px; }}
QWidget[role="plain"], QScrollArea[role="plain"] {{ background-color: transparent; border: none; }}

/* Form controls: one field look for text, numbers and choices. */
QLineEdit, QSpinBox, QComboBox {{
    background-color: palette(base);
    border: 1px solid {C['control_border']};
    border-radius: 6px;
    padding: 4px 8px;
    selection-background-color: {C['accent']};
    selection-color: white;
}}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{ border-color: {C['accent']}; }}
QLineEdit:disabled, QSpinBox:disabled, QComboBox:disabled {{ color: {C['text_disabled']}; border-color: {C['border']}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox::down-arrow {{ image: url("{_glyph('chevron.svg')}"); width: 12px; height: 12px; }}
QComboBox QAbstractItemView {{
    background-color: palette(base);
    border: 1px solid {C['border']};
    border-radius: 8px;
    padding: 4px;
    selection-background-color: {C['accent']};
    selection-color: white;
    outline: none;
}}
QComboBox QAbstractItemView::item {{ min-height: 24px; padding: 4px 8px; border-radius: 6px; }}
QSpinBox::up-button, QSpinBox::down-button {{ border: none; width: 16px; }}

QCheckBox, QRadioButton {{ spacing: 8px; padding: 4px 2px; }}
QCheckBox::indicator, QRadioButton::indicator {{
    width: 16px;
    height: 16px;
    background-color: palette(base);
    border: 1px solid {C['control_border']};
}}
QCheckBox::indicator {{ border-radius: 4px; }}
QRadioButton::indicator {{ border-radius: 8px; }}
QCheckBox::indicator:hover, QRadioButton::indicator:hover {{ border-color: {C['accent']}; }}
QCheckBox::indicator:checked {{ image: url("{_glyph('check.svg')}"); background-color: {C['accent']}; border-color: {C['accent']}; }}
QRadioButton::indicator:checked {{ image: url("{_glyph('dot.svg')}"); background-color: {C['accent']}; border-color: {C['accent']}; }}
QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {{ background-color: {C['muted_bg']}; border-color: {C['border']}; }}

QGroupBox {{
    border: 1px solid {C['border']};
    border-radius: 10px;
    margin-top: 9px;
    padding: 14px 12px 12px 12px;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    top: 0px;
    padding: 0 6px;
    background-color: palette(window);
    color: palette(placeholderText);
    font-size: {FONT_SMALL}px;
    font-weight: 600;
}}

QListWidget {{
    background-color: palette(base);
    border: 1px solid {C['border']};
    border-radius: 10px;
    padding: 4px;
    outline: none;
}}
QListWidget::item {{ border-radius: 6px; }}
QListWidget::item:hover {{ background-color: {C['accent_soft']}; }}
QListWidget::item:selected {{ background-color: {C['accent']}; color: white; }}

QCalendarWidget QWidget#qt_calendar_navigationbar {{ background-color: {C['muted_bg']}; border-radius: 8px; }}
QCalendarWidget QToolButton {{ background: transparent; border: none; color: palette(text); font-weight: 600; padding: 4px 2px; }}
QCalendarWidget QToolButton::menu-indicator {{ image: none; width: 0px; height: 0px; }}
QCalendarWidget QToolButton#qt_calendar_monthbutton {{ padding-right: 0px; margin-right: 0px; }}
QCalendarWidget QToolButton#qt_calendar_prevmonth, QCalendarWidget QToolButton#qt_calendar_nextmonth {{ font-size: 18px; font-weight: 400; padding: 0 8px; }}
QCalendarWidget QSpinBox {{ border: none; background: transparent; font-weight: 600; padding: 0 4px; }}
QCalendarWidget QTableView {{
    background-color: palette(base);
    border: 1px solid {C['border']};
    border-radius: 8px;
    gridline-color: transparent;
    selection-background-color: {C['accent']};
    selection-color: white;
    outline: none;
}}
QCalendarWidget QTableView::item {{ padding: 4px; }}
QCalendarWidget QHeaderView::section {{
    background-color: transparent;
    color: palette(placeholderText);
    border: none;
    font-size: {FONT_SMALL}px;
    font-weight: 600;
    padding: 4px;
}}

QToolButton {{ background: transparent; border: none; color: palette(text); font-weight: 600; }}
QToolButton:hover {{ color: {C['accent']}; }}
QToolButton[role="disclosure"] {{ font-size: 14px; font-weight: 600; padding: 2px 0px; }}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 0; }}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{ background: {C['border_medium']}; border-radius: 4px; min-height: 28px; min-width: 28px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}

QProgressBar {{ background-color: {C['muted_bg']}; border: none; border-radius: 4px; max-height: 8px; }}

QToolTip {{
    background-color: palette(base);
    color: palette(text);
    border: 1px solid {C['border_medium']};
    border-radius: 6px;
    padding: 5px 8px;
}}
"""


def escape_qt_mnemonic(text: str) -> str:
    """Escape literal '&' for Qt widgets so it isn't parsed as a mnemonic."""
    return text.replace("&", "&&")


def resolve_parent(parent, fallback=None) -> Optional[QWidget]:
    """Return a valid QWidget parent or None (guards against QAction bools or test stubs)."""
    if isinstance(parent, QWidget):
        return parent
    if isinstance(fallback, QWidget):
        return fallback
    return None


def make_scroll_area() -> QScrollArea:
    """The scrolling body every window uses: resizes with its content, never scrolls sideways, no frame."""
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    return set_role(scroll, "plain")


def set_prop(widget: QWidget, name: str, value: str) -> QWidget:
    """Set a dynamic property (role, tone, state) that ANKIZIN_STYLE switches on, then restyle."""
    widget.setProperty(name, value)
    _repolish(widget)
    return widget


def set_role(widget: QWidget, role: str) -> QWidget:
    """Give a widget one of the roles defined in ANKIZIN_STYLE. Returns the widget."""
    return set_prop(widget, "role", role)


def set_state(widget: QWidget, state: str) -> None:
    """Switch a widget between its states (chip: active / done / idle; card: selected / idle)."""
    set_prop(widget, "state", state)


def _repolish(widget: QWidget) -> None:
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()


def apply_ankizin_style(widget: QWidget) -> None:
    """Apply the shared Ankizin stylesheet to a dialog or window."""
    widget.setStyleSheet(ANKIZIN_STYLE)


def load_ankizin_pixmap(filename: str = "ankizin.png", size: int = 40) -> QPixmap:
    """Load an image from ankizin/resources scaled crisply for Retina displays."""
    path = RESOURCES_DIR / filename
    pm = QPixmap(str(path))
    if pm.isNull():
        return pm
    try:
        app = QApplication.instance()
        dpr = app.devicePixelRatio() if app else 1.0
    except Exception:
        dpr = 1.0
    target = max(1, round(size * dpr))
    scaled = pm.scaled(
        QSize(target, target),
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    scaled.setDevicePixelRatio(dpr)
    return scaled


def fit_window_to_content(
    dialog: QWidget,
    scroll: QScrollArea,
    content: QWidget,
    chrome: tuple[QWidget | None, ...] = (),
    pref_w: int | None = None,
    pref_h: int = 620,
) -> None:
    """Size a window to its content: no scrolling while the content is small. `chrome` are the fixed parts
    (header, footer) around the scrolling body. Beyond pref_h (or 88% of the screen) the body scrolls.
    Width is the content's, or pref_w when given (never below the content's)."""
    content.layout().activate()
    hint = content.sizeHint()
    body_w = hint.width() + scroll.verticalScrollBar().sizeHint().width()
    body_h = content.heightForWidth(hint.width())  # wrapped labels are taller at the width they get
    if body_h < 0:
        body_h = hint.height()
    chrome_h = sum(part.sizeHint().height() for part in chrome if part is not None)
    avail = (dialog.screen() or QGuiApplication.primaryScreen()).availableGeometry()
    max_w, max_h = int(avail.width() * 0.88), int(avail.height() * 0.88)
    width = body_w if pref_w is None else min(max(pref_w, body_w), max_w)
    dialog.setMinimumSize(min(480, max_w), min(320, max_h))
    dialog.resize(min(width, max_w), min(body_h + chrome_h, pref_h, max_h))


class WindowShell:
    """The one window layout: header with the Ankizin icon, a scrolling body, and a footer.
    Build the body into `layout`, then `seal()` with the footer: that adds it and sizes the window."""

    def __init__(self, dialog: QDialog, title: str, subtitle: str = "") -> None:
        self.dialog = dialog
        self._pref_w: int | None = None
        self.root = QVBoxLayout(dialog)
        self.root.setContentsMargins(0, 0, 0, 0)
        self.root.setSpacing(0)
        self.header = make_header(title, subtitle)
        self.root.addWidget(self.header)
        self.scroll = make_scroll_area()
        self.body = QWidget()
        self.layout = QVBoxLayout(self.body)
        self.layout.setContentsMargins(*PAD_BODY)
        self.layout.setSpacing(GAP_M)
        self.scroll.setWidget(self.body)
        self.root.addWidget(self.scroll, 1)
        self.footer: QWidget | None = None

    def seal(self, footer: QWidget, pref_w: int | None = None) -> None:
        self.footer = footer
        self.root.addWidget(footer)
        self._pref_w = pref_w
        self.fit()

    def fit(self) -> None:
        fit_window_to_content(
            self.dialog, self.scroll, self.body, (self.header, self.footer), pref_w=self._pref_w, pref_h=WINDOW_PREF_H
        )


def fit_dialog_to_screen(
    dialog: QDialog,
    pref_w: int,
    pref_h: int,
    min_w: int = 640,
    min_h: int = 440,
) -> None:
    """Size dialog comfortably while clamping to 88% of screen (13\" MacBook safe)."""
    try:
        screen = dialog.screen() or QGuiApplication.primaryScreen()
        avail = screen.availableGeometry() if screen else None
    except Exception:
        avail = None

    if avail is not None:
        max_w = max(520, int(avail.width() * 0.88))
        max_h = max(420, int(avail.height() * 0.88))
        w = min(pref_w, max_w)
        h = min(pref_h, max_h)
        dialog.setMinimumSize(min(min_w, max_w), min(min_h, max_h))
        dialog.resize(w, h)
    else:
        dialog.setMinimumSize(min_w, min_h)
        dialog.resize(pref_w, pref_h)


def disable_auto_default(dialog: QDialog, keep_primary: Optional[QPushButton] = None) -> None:
    """Prevent every button on macOS from looking like a default action button."""
    for btn in dialog.findChildren(QAbstractButton):
        if isinstance(btn, QPushButton):
            is_primary = keep_primary is not None and btn is keep_primary
            btn.setAutoDefault(is_primary)
            btn.setDefault(is_primary)


def make_header(
    title: str,
    subtitle: str = "",
    right_widget: Optional[QWidget] = None,
    icon_size: int = 38,
) -> QWidget:
    """Clean branded header bar with Ankizin mascot, title, subtitle, and bottom hairline."""
    header = QWidget()

    outer = QVBoxLayout(header)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.setSpacing(0)

    inner = QWidget()
    row = QHBoxLayout(inner)
    row.setContentsMargins(18, 12, 18, 12)
    row.setSpacing(12)

    pm = load_ankizin_pixmap("ankizin.png", icon_size)
    if not pm.isNull():
        logo = QLabel()
        logo.setPixmap(pm)
        logo.setFixedSize(icon_size, icon_size)
        row.addWidget(logo, 0, Qt.AlignmentFlag.AlignVCenter)

    text_col = QVBoxLayout()
    text_col.setSpacing(2)

    title_lbl = set_role(QLabel(title), "title")
    text_col.addWidget(title_lbl)

    if subtitle:
        sub_lbl = set_role(QLabel(subtitle), "muted")
        sub_lbl.setWordWrap(True)
        text_col.addWidget(sub_lbl)

    row.addLayout(text_col, 1)

    if right_widget is not None:
        row.addWidget(right_widget, 0, Qt.AlignmentFlag.AlignVCenter)

    outer.addWidget(inner)

    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setFixedHeight(1)
    set_role(line, "hline")
    outer.addWidget(line)

    return header


def make_card(padding: tuple[int, int, int, int] = (14, 12, 14, 12)) -> tuple[QFrame, QVBoxLayout]:
    """Create a card (role "card") and its inner vertical layout."""
    card = set_role(QFrame(), "card")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(*padding)
    layout.setSpacing(8)
    return card, layout


def make_footer(
    *, primary: QWidget | None = None, secondary: tuple[QWidget, ...] = (), left: QWidget | None = None
) -> QWidget:
    """The one window footer: a hairline, then a row with `left` (a button, or a label that takes the free width),
    the secondary buttons, and the primary action at the right. Callers set the default button themselves."""
    footer = QWidget()
    outer = QVBoxLayout(footer)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.setSpacing(0)
    line = set_role(QFrame(), "hline")
    line.setFrameShape(QFrame.Shape.HLine)
    line.setFixedHeight(1)
    outer.addWidget(line)
    row = QHBoxLayout()
    row.setContentsMargins(18, 16, 18, 16)  # equal space above and below the buttons
    row.setSpacing(12)
    if left is not None:
        if isinstance(left, QAbstractButton):
            set_role(left, "secondary")
            row.addWidget(left)
        else:
            row.addWidget(left, 1)
    row.addStretch()
    for button in secondary:
        set_role(button, "secondary")
        row.addWidget(button)
    if primary is not None:
        row.addWidget(primary)
    outer.addLayout(row)
    return footer


BADGE_TONES = ("accent", "success", "warning", "danger", "neutral")


def make_badge(text: str, tone: str = "neutral") -> QLabel:
    """Create a compact badge; the tone property picks its colours."""
    lbl = set_role(QLabel(text), "badge")
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    set_prop(lbl, "tone", tone if tone in BADGE_TONES else "neutral")
    return lbl


def _make_wrapped_toggle(
    btn: QAbstractButton,
    title: str,
    description: str = "",
    bold_title: bool = True,
) -> QWidget:
    """Pair a checkbox/radio indicator with word-wrapped clickable labels (macOS safe)."""
    row_widget = QWidget()
    row_widget.setCursor(Qt.CursorShape.PointingHandCursor)

    btn.setText("")
    btn.setFixedWidth(22)

    row = QHBoxLayout(row_widget)
    row.setContentsMargins(0, 2, 0, 2)
    row.setSpacing(6)
    row.addWidget(btn, 0, Qt.AlignmentFlag.AlignTop)

    text_col = QVBoxLayout()
    text_col.setContentsMargins(8, 1, 0, 0)  # the gap to the box is part of the text column, not of the platform's indicator
    text_col.setSpacing(3)

    title_lbl = set_role(QLabel(title), "label" if bold_title else "body")
    title_lbl.setWordWrap(True)
    title_lbl.setTextFormat(Qt.TextFormat.RichText)
    text_col.addWidget(title_lbl)

    if description:
        desc_lbl = set_role(QLabel(description), "muted")
        desc_lbl.setWordWrap(True)
        desc_lbl.setTextFormat(Qt.TextFormat.RichText)
        text_col.addWidget(desc_lbl)

    row.addLayout(text_col, 1)

    def _on_press(event) -> None:
        if btn.isEnabled():
            btn.click()
        event.accept()

    row_widget.mousePressEvent = _on_press
    return row_widget


def make_wrapped_checkbox(
    title: str,
    description: str = "",
    checked: bool = True,
    bold_title: bool = True,
) -> tuple[QWidget, QCheckBox]:
    """Create a word-wrapped checkbox row whose text never clips on macOS."""
    cb = QCheckBox()
    cb.setChecked(checked)
    row = _make_wrapped_toggle(cb, title, description=description, bold_title=bold_title)
    return row, cb


def make_wrapped_radio(
    title: str,
    description: str = "",
    checked: bool = False,
    bold_title: bool = True,
) -> tuple[QWidget, QRadioButton]:
    """Create a word-wrapped radio row whose text never clips on macOS."""
    rb = QRadioButton()
    rb.setChecked(checked)
    row = _make_wrapped_toggle(rb, title, description=description, bold_title=bold_title)
    return row, rb


class SegmentedControl(QWidget):
    """A row of chips where exactly one is active."""

    changed = pyqtSignal(str)

    def __init__(
        self,
        options: Iterable[tuple[str, str, str]],
        initial_key: Optional[str] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._options = list(options)
        self._buttons: dict[str, QPushButton] = {}
        self._current: Optional[str] = None

        row = QHBoxLayout(self)
        row.setContentsMargins(3, 3, 3, 3)
        row.setSpacing(2)

        for key, label, tip in self._options:
            btn = set_role(QPushButton(escape_qt_mnemonic(label)), "chip")
            btn.setCheckable(True)
            btn.setAutoDefault(False)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if tip:
                btn.setToolTip(tip)
            btn.clicked.connect(lambda _=False, k=key: self._select(k, emit=True))
            row.addWidget(btn)
            self._buttons[key] = btn

        target = initial_key if initial_key in self._buttons else (self._options[0][0] if self._options else None)
        if target is not None:
            self._select(target, emit=False)

    def current_key(self) -> Optional[str]:
        return self._current

    def set_current(self, key: str, emit: bool = False) -> None:
        if key in self._buttons:
            self._select(key, emit=emit)

    def _select(self, key: str, emit: bool) -> None:
        if self._current == key:
            self._refresh_styles()
            return
        self._current = key
        self._refresh_styles()
        if emit:
            self.changed.emit(key)

    def _refresh_styles(self) -> None:
        for key, btn in self._buttons.items():
            active = key == self._current
            btn.setChecked(active)
            set_state(btn, "active" if active else "idle")


class StepRail(QWidget):
    """Vertical numbered step rail for the Onboarding Wizard."""

    step_clicked = pyqtSignal(str)

    def __init__(self, steps: list[tuple[str, str]], parent: Optional[QWidget] = None, width: int = 168) -> None:
        super().__init__(parent)
        self.setFixedWidth(width)
        self._steps = steps
        self._labels: dict[str, QLabel] = {}
        self._clickable: set[str] = set()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 2, 2, 0)
        layout.setSpacing(4)

        for key, title in steps:
            lbl = QLabel()
            lbl.setTextFormat(Qt.TextFormat.RichText)
            lbl.setWordWrap(True)
            lbl.linkActivated.connect(lambda _=None, k=key: self._on_link(k))
            layout.addWidget(lbl)
            self._labels[key] = lbl

        layout.addStretch()

    def _on_link(self, key: str) -> None:
        if key in self._clickable:
            self.step_clicked.emit(key)

    def set_state(
        self,
        current: str,
        done_steps: set[str],
        skipped_steps: set[str],
        revisitable: Callable[[str], bool],
    ) -> None:
        self._clickable.clear()
        for idx, (key, title) in enumerate(self._steps, 1):
            lbl = self._labels[key]
            safe_title = html.escape(title)
            if key == current:
                lbl.setText(
                    f"<div style='padding:5px 8px;border-radius:7px;font-size:{FONT_SMALL}px;"
                    f"background:{C['accent_soft']};color:{C['accent']};font-weight:700;'>"
                    f"{idx}. {safe_title}</div>"
                )
            elif revisitable(key):
                self._clickable.add(key)
                mark = "–" if key in skipped_steps else "✓"
                color = "gray" if key in skipped_steps else C["success"]
                lbl.setText(
                    f"<div style='padding:4px 8px;font-size:{FONT_SMALL}px;'>"
                    f"<span style='color:{color};font-weight:700;'>{mark}</span>&nbsp; "
                    f"<a href='#' style='color:{C['accent']};text-decoration:none;'>{safe_title}</a></div>"
                )
            elif key in skipped_steps:
                lbl.setText(
                    f"<div style='padding:4px 8px;font-size:{FONT_SMALL}px;opacity:0.7;'>–&nbsp; {safe_title} (übersprungen)</div>"
                )
            elif key in done_steps:
                lbl.setText(
                    f"<div style='padding:4px 8px;font-size:{FONT_SMALL}px;'>"
                    f"<span style='color:{C['success']};font-weight:700;'>✓</span>&nbsp; {safe_title}</div>"
                )
            else:
                lbl.setText(
                    f"<div style='padding:4px 8px;font-size:{FONT_SMALL}px;opacity:0.7;'>{idx}. {safe_title}</div>"
                )
