# layer-workflow

Плагин команды Layer для работы над задачами и экспериментами. Плагин помогает управлять жизненным циклом задач в Linear, структурировать изменения, открывать PR и передавать его на ревью. В исследовательской задаче плагин помогает записать гипотезу, собрать запуски экспериментов и их результаты в одной карточке, зафиксировать принятое решение.

Каждый скилл можно вызвать отдельно.

| Скилл                                                                        | Когда использовать                                                                                   |
| ---------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| [layer-start-task](skills/layer-start-task/SKILL.md)                         | Взять задачу из Linear в работу и подготовить рабочую ветку.                                         |
| [layer-experiment-card](skills/layer-experiment-card/SKILL.md)               | Записать гипотезу, сравнить запуски с бейзлайном и зафиксировать вывод.                              |
| [layer-update-experiment-docs](skills/layer-update-experiment-docs/SKILL.md) | Обновить индекс и граф экспериментов, а при изменении текущего состояния модели — `module-state.md`. |
| [layer-lint](skills/layer-lint/SKILL.md)                                     | Проверить и отформатировать изменённые Python-файлы.                                                 |
| [layer-commit](skills/layer-commit/SKILL.md)                                 | Собрать связанные изменения в коммит.                                                                |
| [layer-create-pr](skills/layer-create-pr/SKILL.md)                           | Подготовить описание и открыть pull request.                                                         |
| [layer-review-pr](skills/layer-review-pr/SKILL.md)                           | Провести ревью pull request.                                                                         |
| [layer-end-task](skills/layer-end-task/SKILL.md)                             | Зафиксировать итог в задаче Linear, связать задачу с PR и перевести её статус в `In Review`.         |

Для работы с задачами подключите mcp Linear, для работы с pull request нужен доступ к GitHub через `gh`. Шаблоны и правила документации входят в плагин. Готовые тексты вычитывает независимый редактор.

[Конвенции](docs/conventions.md) · [Стайлгайд](docs/styleguide.md) · [Шаблоны](docs/templates)

## Подключение плагина

Для установки нужен доступ к приватному репозиторию [gracikk-ds/layer-workflow](https://github.com/gracikk-ds/layer-workflow) по HTTPS. Если вы используете GitHub CLI, войдите через `gh auth login` и выполните `gh auth setup-git`. Затем выполните команды для своего клиента в терминале и откройте новую сессию в рабочем проекте.

**Claude Code**

```bash
claude plugin marketplace add https://github.com/gracikk-ds/layer-workflow.git
claude plugin install layer-workflow@layer-team
```

Для подготовки коммита вызовите `/layer-workflow:layer-commit` в Claude Code. Если у вас есть локальный клон плагина, для разового подключения запустите `claude --plugin-dir ~/projects/layer-workflow` из рабочего проекта.

[Плагины Claude Code](https://code.claude.com/docs/en/plugins/overview)

**Codex CLI**

```bash
codex plugin marketplace add https://github.com/gracikk-ds/layer-workflow.git
codex plugin add layer-workflow@layer-team
```

Для регистрации редактора `scientific_editor` во всех локальных сессиях Codex скачайте его конфигурацию через GitHub CLI.

```bash
mkdir -p ~/.codex/agents
editor_file=$(mktemp) &&
  gh api -H 'Accept: application/vnd.github.raw+json' \
    repos/gracikk-ds/layer-workflow/contents/.codex/agents/scientific_editor.toml > "$editor_file" &&
  mv -i "$editor_file" ~/.codex/agents/scientific_editor.toml
```

Для регистрации только в одном проекте сохраните [конфигурацию редактора](.codex/agents/scientific_editor.toml) в `.codex/agents/` этого проекта. При изменении инструкций редактора обновите локальную копию.

[Плагины Codex](https://developers.openai.com/plugins/build/plugins) · [Пользовательские агенты Codex](https://developers.openai.com/codex/subagents)

## Подключение CLI

Команда `layer-docs` собирает и проверяет индекс и граф экспериментов. Для неё нужен Python 3.11 или новее. Установите инструмент через pipx.

```bash
pipx install git+https://github.com/gracikk-ds/layer-workflow.git
```
