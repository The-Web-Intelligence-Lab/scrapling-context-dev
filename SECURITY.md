# Security

> **Context.dev supports this work** through its ambassador program. These tools call Context.dev when a page needs a rendered browser, Markdown, or structured extraction. New Context.dev accounts get **25% off for 6 months** with the code `DAVIS25OFF` or [this link](https://link.context.dev/davis-jerry).


Report vulnerabilities privately to davis@neftransit.net. Do not open a public issue that contains a secret, a token, or a proof of concept against a third-party site.

This package refuses non-public target URLs and embedded credentials before calling Context.dev. That check does not control DNS resolution or redirects performed by Context.dev. Request cookies and authorization headers are not forwarded.
