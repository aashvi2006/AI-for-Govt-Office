# Phase 11 — Accessibility and Multilingual Support

Implemented:
- Citizen portal English/Hindi language selector and localized citizen navigation and assistant UI.
- Language parameter for assistant responses (English/Hindi), including greeting, thanks, help and no-match handling; Hindi assistant response framing for service catalogue retrieval. Catalogue content itself is retained in its source language and not falsely translated.
- Hindi-aware normalization and tokenization for catalogue matching.
- Citizen Assistant voice input using browser SpeechRecognition/WebkitSpeechRecognition (if browser supports it), with Hindi/English locale.
- Browser text-to-speech for assistant messages (Hindi/English locale), with stop/cancel behavior before reading another message.
- Accessible chat log, live status/error regions, input labels, source labels, character counter, accessible buttons, skip-to-content link, keyboard focus styling and reduced-motion CSS.
- No additional packages or DB migrations.

Limitations:
- This is a bilingual citizen-navigation/assistant layer, not a full translation of every citizen/admin/officer page.
- Service catalogue source records and application data are not machine translated. Hindi output wraps/reframes catalogue source facts in Hindi but those source descriptions may remain English.
- Voice support is browser-dependent and requires permission; no voice recording is uploaded except recognition transcript sent as ordinary assistant query.
- Regional-language OCR and automatic document translation are not implemented in this phase.
- Frontend build and browser E2E could not be verified because npm dependencies were not available offline.
