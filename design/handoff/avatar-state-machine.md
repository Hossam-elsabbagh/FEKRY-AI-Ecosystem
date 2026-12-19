# Avatar state machine

Editable layers: body, face, status. Shell bounds and face placement remain identical across the 16 SVG states. Greeting/success have a wider smile; sleeping has closed eyes. Other states currently use badge changes with the same face. Three-quarter and light variants on the character sheet are design studies, not extra runtime states.

Idle → greeting → idle. Foreground wake detection or push-to-talk → listening. Listening → transcript review → processing; timeout → no-speech; denied permission → microphone-disabled. Processing → clarification or planning. Clarification → reviewed input → planning. Planning → confirmation. Confirmation → executing only after explicit approval; decline → idle. Any edit invalidates approval and returns to confirmation. Executing → success / partial-success / error. Speaking can be stopped into idle. Offline is a capability condition, not a failure of local tasks. Sleeping is decorative idle suppression, not background microphone behavior.

Priorities: permission/error feedback > confirmation > execution > speech/listening > decorative idle. Do not blink over essential status. Freeze continuous animation when backgrounded or reduced motion is enabled. Do not infer user emotion.

Implementation: Compose state holder owns state; UI renders vector layers. Rive/Lottie may be evaluated later, but neither runtime file is provided or claimed. Speaking/listening waveform here is scripted, never live amplitude analysis.
