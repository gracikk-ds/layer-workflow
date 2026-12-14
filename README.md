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

Для работы с задачами подключите Linear через MCP. Для работы с pull request нужен доступ к GitHub через `gh`. Шаблоны и правила документации входят в плагин.

[Конвенции](docs/conventions.md) · [Стайлгайд](docs/styleguide.md) · [Шаблоны](docs/templates)

## Подключение плагина

Для установки нужен доступ к приватному репозиторию [gracikk-ds/layer-workflow](https://github.com/gracikk-ds/layer-workflow) по HTTPS. Если вы используете GitHub CLI, войдите через `gh auth login` и выполните `gh auth setup-git`. Затем выполните команды для своего клиента в терминале.

### Claude Code

```bash
claude plugin marketplace add https://github.com/gracikk-ds/layer-workflow.git
claude plugin install layer-workflow@layer-team
```

Откройте новую сессию в рабочем проекте. Claude Code автоматически загрузит [редактора](agents/scientific-editor.md) из каталога `agents/` плагина. Скиллы вызывают его для вычитки текстов по имени `layer-workflow:scientific-editor`.

Для подготовки коммита вызовите `/layer-workflow:layer-commit` в Claude Code. Если у вас есть локальный клон плагина, для разового подключения запустите `claude --plugin-dir ~/projects/layer-workflow` из рабочего проекта.

[Плагины Claude Code](https://code.claude.com/docs/en/plugins/overview)

### Codex CLI

```bash
codex plugin marketplace add https://github.com/gracikk-ds/layer-workflow.git
codex plugin add layer-workflow@layer-team
```

Эти команды устанавливают скиллы. Для вычитки текстов отдельно подключите редактора `scientific_editor`. Codex читает конфигурации агентов из каталога пользователя или рабочего проекта. Файл внутри установленного плагина автоматически в эти каталоги не попадает.

Чтобы подключить редактора **во всех проектах**, скачайте его конфигурацию через GitHub CLI.

```bash
mkdir -p ~/.codex/agents
editor_file=$(mktemp) &&
  gh api -H 'Accept: application/vnd.github.raw+json' \
    repos/gracikk-ds/layer-workflow/contents/.codex/agents/scientific_editor.toml > "$editor_file" &&
  mv -i "$editor_file" ~/.codex/agents/scientific_editor.toml
```

Чтобы подключить редактора **только в одном проекте**, сохраните [scientific_editor.toml](.codex/agents/scientific_editor.toml) в каталоге `.codex/agents/` в корне этого проекта.

После установки откройте новую сессию Codex. Если инструкции редактора изменятся, обновите локальную копию TOML отдельно от плагина.

[Плагины Codex](https://developers.openai.com/plugins/build/plugins) · [Пользовательские агенты Codex](https://developers.openai.com/codex/subagents)

## Подключение CLI

Команда `layer-docs` собирает и проверяет индекс и граф экспериментов. Для неё нужен Python 3.11 или новее. Установите инструмент через pipx.

```bash
pipx install git+https://github.com/gracikk-ds/layer-workflow.git
```
