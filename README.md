# layer-workflow

Общий рабочий процесс команды Layer для разработки и исследований. В любом репозитории команды можно взять задачу из Linear, подготовить изменения, открыть PR и передать его на ревью. Для исследовательских задач плагин также помогает вести карточки экспериментов и фиксировать, какие результаты повлияли на решение.

Каждый скилл можно вызвать отдельно.

| Скилл | Когда использовать |
| --- | --- |
| [layer-start-task](skills/layer-start-task/SKILL.md) | Взять задачу в работу и подготовить рабочую ветку. |
| [experiment](skills/experiment/SKILL.md) | Записать гипотезу, сравнить запуски с бейзлайном и зафиксировать вывод. |
| [docs](skills/docs/SKILL.md) | Обновить описание проекта, гайд или сведения о выбранных весах. |
| [layer-lint](skills/layer-lint/SKILL.md) | Проверить и отформатировать изменённые Python-файлы. |
| [layer-commit](skills/layer-commit/SKILL.md) | Собрать связанные изменения в коммит. |
| [layer-create-pr](skills/layer-create-pr/SKILL.md) | Подготовить описание и открыть pull request. |
| [layer-review-pr](skills/layer-review-pr/SKILL.md) | Проверить изменения в pull request. |
| [layer-end-task](skills/layer-end-task/SKILL.md) | Зафиксировать итог в Linear, связать задачу с PR и перевести её в ревью. |

Для работы с задачами подключите Linear, для работы с pull request нужен доступ к GitHub. Шаблоны и правила документации входят в плагин. Готовые тексты вычитывает независимый редактор. [Конвенции](docs/conventions.md) · [Стайлгайд](docs/styleguide.md) · [Шаблоны](docs/templates)

## Подключение плагина

Выполните команды для выбранного клиента из локального клона `layer-workflow`. Затем откройте новую сессию в репозитории исследовательского проекта.

**Claude Code**

```bash
claude plugin marketplace add "$PWD"
claude plugin install layer-workflow@layer-team
```

Например, для подготовки коммита вызовите `/layer-workflow:layer-commit`. Для разового подключения запустите `claude --plugin-dir ~/projects/layer-workflow` из рабочего проекта. [Плагины Claude Code](https://code.claude.com/docs/en/plugins/overview).

**Codex CLI**

```bash
codex plugin marketplace add "$PWD"
codex plugin add layer-workflow@layer-team
mkdir -p ~/.codex/agents
cp -i .codex/agents/scientific_editor.toml ~/.codex/agents/
```

Последние две команды регистрируют независимого редактора `scientific_editor` для локальных сессий Codex. Для регистрации в одном проекте можно поместить тот же TOML в `.codex/agents/` этого проекта. При обновлении промпта обновите и копию TOML. [Плагины Codex](https://developers.openai.com/plugins/build/plugins) · [Пользовательские агенты Codex](https://developers.openai.com/codex/subagents).

## Подключение CLI

Команда `layer-docs` собирает и проверяет индекс и граф экспериментов. Для неё нужен Python 3.11 или новее. Из локального клона установите инструмент в отдельное окружение, например через pipx. Команды установки выполняются один раз.

```bash
cd ~/projects/layer-workflow
pipx install .
```

## Первая серия

Из корня исследовательского репозитория попросите агента, например: «Заведи серию для проверки влияния ширины декодера на резкость изображений. Исходная модель — …». Скилл `experiment` создаст карточку со статусом `idea`. Вручную можно начать с [шаблона эксперимента](docs/templates/experiment.md), подставив заголовок, даты, модуль, ответственного и гипотезу.

- Для проекта в целом используйте `docs/experiments/YYYY-MM-DD-slug.md`. В поле `module` укажите стабильное имя проекта.
- Для отдельного модуля используйте `<module>/docs/experiments/YYYY-MM-DD-slug.md` и имя каталога модуля. Обе структуры могут сосуществовать. Slug с датой уникален во всём проекте.

По мере обучения добавляйте полные имена запусков, конфиги, ClearML task ID, commit, путь к checkpoint и шаг. В результатах сначала укажите метрики бейзлайна, затем результаты запусков на том же протоколе. Для решения по качеству обязателен попарный визуальный просмотр результатов с бейзлайном на одних и тех же изображениях или видео.

```bash
layer-docs build
layer-docs check
```

Обе команды запускаются из корня исследовательского репозитория. Первая обновляет `index.md` и `graph.canvas` рядом с карточками, вторая завершится с ошибкой при некорректных метаданных, неразрешённых связях карточек или устаревших артефактах. Граф размещает родителей слева от потомков и учитывает даты создания. Научные выводы и материалы визуального сравнения проверяет автор.

## Проверка перед коммитом

Если CLI установлен у команды локально, в `.pre-commit-config.yaml` рабочего проекта можно добавить:

```yaml
repos:
  - repo: local
    hooks:
      - id: layer-docs-check
        name: Check experiment documentation
        entry: layer-docs check
        language: system
        pass_filenames: false
        always_run: true
```

В CI установите CLI той же версии и выполните `layer-docs check` из корня проекта. Для подключения по Git-ревизии репозиторий также предоставляет хук `layer-docs-check`.

## Разработка

В окружении разработчика установите пакет с тестовыми зависимостями и запустите проверки.

```bash
python -m pip install -e '.[test]'
python -m pytest -q
```
