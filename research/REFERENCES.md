# References (QNX OS 8.0 documentation we relied on)

We read these pages while building Hold My Paw. They are QNX's documentation; we link to them rather
than copy them.

- Security policy language (types, abilities, `allow_attach`, `mount_point`, custom classes):
  https://www.qnx.com/developers/docs/8.0/com.qnx.doc.security.system/topic/manual/secpol_language.html
- Using security policies (secpolgenerate learning, secpolcompile, secpolpush):
  https://www.qnx.com/developers/docs/8.0/com.qnx.doc.security.system/topic/manual/using_security_policies.html
- Security policy types:
  https://www.qnx.com/developers/docs/8.0/com.qnx.doc.security.system/topic/manual/using_security_policy_types.html
- Customizing permissions using a security policy (custom permission classes, `secpol_check_permission()`):
  https://www.qnx.com/developers/docs/8.0/com.qnx.doc.security.system/topic/manual/restrict_permissions_by_object.html
- `slm` (System Launch and Monitor):
  https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/s/slm.html

USB audio on the Pi 5 has its own research note with sources: [`usb-audio-pi5.md`](usb-audio-pi5.md).
