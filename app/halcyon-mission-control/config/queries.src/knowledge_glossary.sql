-- Business glossary (B07), for the "Knowledge used" popup.
SELECT term, definition, maps_to, owner FROM {{catalog}}.{{schema}}.glossary ORDER BY term
