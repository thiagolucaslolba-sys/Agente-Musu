from scripts.validate_merge_attribution import (
    CANONICAL_ATTRIBUTION,
    MARKER,
    GUARDED_PATHS,
    validate_texts,
)


def _files(memory="", queue="", log=""):
    values = {
        "CENTRAL/MEMORY.md": memory,
        "CENTRAL/QUEUE.md": queue,
        "CENTRAL/LOG.md": log,
    }
    return {path: values[path] for path in GUARDED_PATHS}


def _marked(body=""):
    return f"historico anterior\n\n{MARKER}\n\n{body}"


def test_canonical_muse_delegation_attribution_passes():
    closure = (
        "PR #99 integrada após " + CANONICAL_ATTRIBUTION
        + "; revisão Muse NO_BLOCKERS."
    )
    assert validate_texts(
        _files(memory=_marked(closure), queue=_marked(), log=_marked())
    ) == []


def test_direct_thiago_merge_attribution_fails_with_expected_phrase():
    closure = "PR #99 integrada após autorização direta de Thiago."
    errors = validate_texts(
        _files(memory=_marked(closure), queue=_marked(), log=_marked())
    )
    assert len(errors) == 1
    assert CANONICAL_ATTRIBUTION in errors[0]


def test_historical_pre_marker_records_are_not_rewritten_or_rejected():
    historical = (
        "## M-20261211-011\n"
        "Status: concluído por autorização direta de Thiago para merge da PR antiga."
    )
    assert validate_texts(
        _files(
            memory=historical + "\n\n" + MARKER,
            queue="histórico: Thiago autorizou PR antiga.\n" + MARKER,
            log="fechamento histórico: autorização direta de Thiago.\n" + MARKER,
        )
    ) == []


def test_new_queue_and_log_closures_are_also_guarded():
    bad = "Fechamento: Thiago autorizou o merge da PR #99."
    errors = validate_texts(
        _files(memory=_marked(), queue=_marked(bad), log=_marked(bad))
    )
    assert len(errors) == 2
    assert all(CANONICAL_ATTRIBUTION in error for error in errors)
