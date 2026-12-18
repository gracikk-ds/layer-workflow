# layer-workflow

Плагин команды Layer для работы над задачами и экспериментами. Плагин помогает управлять жизненным циклом задач в Linear, структурировать изменения, открывать PR и передавать его на ревью. В исследовательской задаче плагин помогает записать гипотезу, собрать запуски экспериментов и их результаты в одной карточке, зафиксировать принятое решение.

Каждый скилл можно вызвать отдельно.

| Скилл                                                                        | Когда использовать                                                                                   |
| ---------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| [layer-start-task](skills/layer-start-task/SKILL.md)                         | Взять задачу из Linear в работу и подготовить рабочую ветку.                                         |
| [layer-experiment-card](skills/layer-experiment-card/SKILL.md)               | Вести карточку серии экспериментов, обновлять индекс и граф.                                         |
| [layer-dataset-card](skills/layer-dataset-card/SKILL.md)                     | Описать обучающий датасет или валидационную выборку, добавить версию или уточнить описание.         |
| [layer-mixture-card](skills/layer-mixture-card/SKILL.md)                     | Описать смесь датасетов или проверить, на каких данных обучали модель в конкретном запуске.          |
| [layer-module-state](skills/layer-module-state/SKILL.md)                     | Зафиксировать выбор модели, обновить её метрики или описать известные проблемы.                      |
| [layer-queue-status](skills/layer-queue-status/SKILL.md)                     | Проверить доступность GPU и очередь ожидания training-jobs в ML Space через SSH на video_sr_6.       |
| [layer-lint](skills/layer-lint/SKILL.md)                                     | Проверить и отформатировать изменённые Python-файлы.                                                 |
| [layer-commit](skills/layer-commit/SKILL.md)                                 | Собрать связанные изменения в коммит.                                                                |
| [layer-create-pr](skills/layer-create-pr/SKILL.md)                           | Подготовить описание и открыть pull request.                                                         |
| [layer-review-pr](skills/layer-review-pr/SKILL.md)                           | Провести ревью pull request.                                                                         |
| [layer-end-task](skills/layer-end-task/SKILL.md)                             | Зафиксировать итог в задаче Linear, связать задачу с PR и перевести её статус в `In Review`.         |

Для работы с задачами подключите Linear через MCP. Для работы с pull request нужен доступ к GitHub через `gh`. Шаблоны и правила документации входят в плагин.

В эксперименте и состоянии модели указываем, на каких данных модель обучали и оценивали. Из [карточки смеси](docs/templates/data_mixture.md) можно перейти к каждой версии [обучающего датасета](docs/templates/dataset.md). Рядом с метриками даём ссылку на [валидационную выборку](docs/templates/validation_dataset.md).

[Конвенции](docs/conventions.md) · [Стайлгайд](docs/styleguide.md) · [Шаблоны](docs/templates)

## Подключение плагина

Для установки нужен доступ к приватному репозиторию [gracikk-ds/layer-workflow](https://github.com/gracikk-ds/layer-workflow) по HTTPS. Если вы используете GitHub CLI, войдите через `gh auth login` и выполните `gh auth setup-git`. Затем выполните команды для своего клиента в терминале.

### Claude Code

```bash
claude plugin marketplace add https://github.com/gracikk-ds/layer-workflow.git
claude plugin install layer-workflow@layer-team
```

Для того, чтобы начать пользоваться плагином, откройте новую сессию Claude Code.

[Плагины Claude Code](https://code.claude.com/docs/en/plugins/overview)

### Codex CLI

```bash
codex plugin marketplace add https://github.com/gracikk-ds/layer-workflow.git
codex plugin add layer-workflow@layer-team
```

Для вычитки текстов подключите редактора `scientific_editor`. Чтобы он был доступен **во всех проектах**, скачайте его конфигурацию через GitHub CLI.

```bash
mkdir -p ~/.codex/agents
editor_file=$(mktemp) &&
  gh api -H 'Accept: application/vnd.github.raw+json' \
    repos/gracikk-ds/layer-workflow/contents/.codex/agents/scientific_editor.toml > "$editor_file" &&
  mv -i "$editor_file" ~/.codex/agents/scientific_editor.toml
```

Чтобы подключить редактора **только в одном проекте**, сохраните [scientific_editor.toml](.codex/agents/scientific_editor.toml) в каталоге `.codex/agents/` в корне проекта.

Для того, чтобы начать пользоваться плагином, откройте новую сессию Codex.

[Плагины Codex](https://developers.openai.com/plugins/build/plugins) · [Пользовательские агенты Codex](https://developers.openai.com/codex/subagents)

## Подключение CLI

Команда `layer-docs` собирает и проверяет индекс и граф экспериментов. Для неё нужен Python 3.11 или новее. Установите инструмент через pipx.

```bash
pipx install git+https://github.com/gracikk-ds/layer-workflow.git
```
