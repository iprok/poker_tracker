# Дизайн-система

Используй токены из [tokens.css](src/assets/styles/tokens.css) и готовые элементы
из [каталога компонентов](src/components/).

- Только тёмная тема, шрифт Geist, иконки Lucide. Используй `primary` (сукно),
  `gold`, `destructive`. Не добавляй цвета и не указывай hex-коды в компонентах.
- Итоги: плюс — `primary`, минус — `destructive`, ноль — обычный текст (`toneOf` в `utils/format.ts`).
  Знак минуса — типографский `−`.
- Деньги и фишки — всегда `tabular-nums`. Используй `formatMoney` и `formatChips` для выбранного языка.
- Фон входа и кабинета — `public/images/poker-table*.webp` (1672 и 960 px, горизонтальный).
- Знак бренда — `BrandMark` (золотая фишка с ♠).
- Экран игры: основные действия (Закуп / Выход) — в нижней панели над таб-баром, одной рукой;
  каждое — через подтверждение (`BottomSheetConfirm`, выход — `QuitSheet`).
- Графики — простой SVG, как в [RoiChart.vue](src/components/stats/RoiChart.vue).
