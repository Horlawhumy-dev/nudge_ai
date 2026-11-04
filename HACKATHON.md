# What was built during the hackathon

Meta Global AI Developer Hackathon, Startups track. Window: Oct 26 (kickoff) to Nov 4, 2026.

## The baseline

The git tag `pre-hackathon-baseline` marks commit `2eabf62` ("Port backend phases 1-2 verbatim from nudgeai_bend"). It is the pre-event backend, started Sept 27 in a separate repository and imported unchanged:

- FastAPI service with auth, habits, tasks and memory with pgvector search
- A model router and a confirm-gated tool loop (proposals), on a different model provider
- Alembic migrations 0001 and 0002

Anything in the repo that is not in that backend import is new work. The Expo app was not part of the import: it was written in this repository from Oct 27 (earlier mobile work was onboarding on a mock API in the old repository and is not carried over). Some mobile commits come before the tag in the history, so use the list below, not only the tag diff, to see the mobile work.

See exactly what changed in the backend:

```bash
git diff pre-hackathon-baseline..main -- nudgeai_backend
git log pre-hackathon-baseline..main --oneline
```

## New during the hackathon

**Meta models**
- Replaced the previous provider with the Meta Model API and Baseten (Muse Spark 1.2, 1.3 and Muse Spark Open 1026) behind the tiered router
- Muse Voice Transcribe: file route (`POST /speech/transcribe`) and live transcription over a WebSocket relay
- Photo-to-tasks with Muse Spark vision (`POST /vision/extract`)
- Spoken replies through ElevenLabs (the one non-Meta AI service)

**Backend**
- Nudge Decision Engine, scheduler and worker (quiet hours, cooldowns, snooze history, habit stacking, streak protection, morning digest, task reminders)
- Insights, analytics and weekly report
- Agent traces stored per chat turn and readable through the API
- Notification inbox, device registration, Expo and Firebase push
- Habits, tasks, account and settings expansion (recurring tasks, undo, plan limits, paging, avatars with Cloudinary, data export)

**Mobile app (Expo, written during the window)**
- Splash, intro, auth with emailed codes, onboarding quiz
- Home, Habits, Tasks, Chat (proposals with confirm and edit), Progress, Profile and Settings screens wired to the real backend
- Voice mode, photo-to-tasks, notification inbox, Firebase push client

## Not done

- No end-to-end run on a real device: push, the microphone and photo upload are untested on a phone
- No model-eval suite; billing is a stub; email change is not in the app
- Not deployed to a public host
