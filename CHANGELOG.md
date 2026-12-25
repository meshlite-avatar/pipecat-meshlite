# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed

- `spoken_language_of()` takes Spanish, Portuguese and Italian for French far less often.
  Words these languages share with French ("la", "que", "un") and accents are not enough on
  their own, and common words or letters of other languages count against French and
  English. When it is not sure it answers `None` and the lips keep their model. One limit
  remains: a French name in a Spanish reply ("Notre-Dame de Paris") can be enough to answer
  French. Japanese text with kana is no longer taken for Chinese.

### Changed

- `spoken_language_of()` knows more French and English words.

## [0.1.1] - 2026-11-25

### Changed

- README: the face start-up is described without a timing figure.

## [0.1.0] - 2026-11-24

### Added

- `MeshLiteAvatarProcessor`: answers the page's `meshlite-session` RTVI request with a
  MeshLite client session (`audio: "track"`), at most `max_sessions` requests per
  connection, refusals included. It sends `meshlite-language` when the language the bot
  speaks changes, read from the text the TTS pushes (`set_language()` for a deliberate
  switch). The bot's audio passes through untouched.
- `MeshLiteClient`: creates MeshLite client sessions from a server.
- `to_meshlite_language()`: maps Pipecat languages to MeshLite lip models;
  `spoken_language_of()`: the language of a text, same rule as the MeshLite web SDK.
- One-file example (`examples/bot.py`) and `pipecat eval` scenarios.
- Tested with Pipecat 1.16.0 and 1.15.0.
