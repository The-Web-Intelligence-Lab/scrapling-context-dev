# Security

Report vulnerabilities privately to davis@neftransit.net. Do not open a public issue that contains a secret, a token, or a proof of concept against a third-party site.

This package refuses non-public target URLs and embedded credentials before calling Context.dev. That check does not control DNS resolution or redirects performed by Context.dev. Request cookies and authorization headers are not forwarded.
