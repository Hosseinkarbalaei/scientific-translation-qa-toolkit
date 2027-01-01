# Security and document privacy

The toolkit is an alpha local research aid, not a hardened document-processing service. The review web workspace binds loopback only; do not expose it through a tunnel, proxy, or shared network. Treat PDF/DOCX and image parsers as handling potentially unsafe input; use only authorized documents and keep dependencies current.

Translation job JSON, extracted text, evidence reports and source/target files may contain confidential material. Keep them local and review before sharing. Public examples and tests must use original synthetic fixtures, not textbooks or private documents. Do not commit customer records, API keys or private translations.

For a suspected security or privacy issue, use the repository’s private vulnerability reporting if available or contact the repository owner privately through established contact channels. Include affected version/commit and a minimal synthetic reproduction; do not post sensitive input in a public issue. No response SLA or security certification is claimed.
