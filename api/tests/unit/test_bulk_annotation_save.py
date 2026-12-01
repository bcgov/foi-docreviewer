"""Bulk annotation save (POST /api/annotation with 2..250 annotations).

A batch that mixed new and existing annotations raised KeyError in __bulknewannotations / __bulknewsections. The
error was logged and swallowed, the archive step still ran, annotationservice deleted the replaced (existingId)
annotations and the endpoint answered 201 status true. End-to-end reproduction: foi-dev-environment
e2e-ui/tests/reviewer/bulk-annotation-save.spec.ts (@reviewer-bulk-save).

The save path now runs in one transaction owned by annotationservice.saveannotation: the models stage rows without
committing and raise on errors, the service commits once or rolls everything back.
"""

from unittest.mock import MagicMock, patch

import pytest

from reviewer_api.models.AnnotationSections import AnnotationSection
from reviewer_api.models.Annotations import Annotation
from reviewer_api.models.db import db
from reviewer_api.models.default_method_result import DefaultMethodResult
from reviewer_api.services.annotationservice import annotationservice

LAYER = 1
USER = {"userid": "foiintake@idir"}


def _annot(name, existingid=None):
    return {
        "name": name,
        "page": 0,
        "xml": f'<square name="{name}"/>',
        "sectionsschema": '{"foiministryrequestid": 1}',
        "docid": 10,
        "docversion": 1,
        "existingid": existingid,
    }


@pytest.fixture
def session():
    # The models and the service share one Flask-SQLAlchemy object, so one patch covers them all.
    s = MagicMock()
    with patch.object(db, "session", s):
        yield s


def _inserted(session):
    session.bulk_insert_mappings.assert_called_once()
    return {row["annotationname"]: row for row in session.bulk_insert_mappings.call_args[0][1]}


# --- models: mixed batches -------------------------------------------------------------------------------------------


def test_mixed_annotation_batch_inserts_every_annotation_with_its_version(session):
    existing = {"old": {"annotationid": 77, "version": 3}}
    with patch.object(Annotation, "_Annotation__getbulkannotationkey", return_value=existing):
        result = Annotation.saveannotations([_annot("old"), _annot("new")], LAYER, USER)

    assert result.success is True
    rows = _inserted(session)
    assert (rows["old"]["version"], rows["old"]["annotationid"]) == (4, 77)
    assert rows["new"]["version"] == 1
    assert "annotationid" not in rows["new"]  # assigned by the sequence
    session.commit.assert_not_called()


def test_mixed_section_batch_inserts_every_section_with_its_version(session):
    existing = {"old": {"id": 5, "version": 2}}
    with patch.object(AnnotationSection, "_AnnotationSection__getbulksectionkey", return_value=existing):
        result = AnnotationSection.savesections([_annot("old"), _annot("new")], LAYER, 1, USER)

    assert result.success is True
    rows = _inserted(session)
    assert (rows["old"]["version"], rows["old"]["id"]) == (3, 5)
    assert (rows["new"]["version"], rows["new"]["id"]) == (1, None)
    session.commit.assert_not_called()


def test_failed_bulk_insert_raises_and_does_not_archive(session):
    annots = [_annot("a"), _annot("b")]
    session.bulk_insert_mappings.side_effect = RuntimeError("insert failed")
    with patch.object(Annotation, "_Annotation__getbulkannotationkey", return_value={}), patch.object(
        Annotation, "_Annotation__bulkarchiveannotation"
    ) as archive:
        with pytest.raises(RuntimeError, match="insert failed"):
            Annotation.saveannotations(annots, LAYER, USER)

    archive.assert_not_called()
    session.commit.assert_not_called()


def test_failed_bulk_section_insert_raises_and_does_not_archive(session):
    annots = [_annot("a"), _annot("b")]
    session.bulk_insert_mappings.side_effect = RuntimeError("insert failed")
    with patch.object(AnnotationSection, "_AnnotationSection__getbulksectionkey", return_value={}), patch.object(
        AnnotationSection, "_AnnotationSection__bulkarchivesections"
    ) as archive:
        with pytest.raises(RuntimeError, match="insert failed"):
            AnnotationSection.savesections(annots, LAYER, 1, USER)

    archive.assert_not_called()
    session.commit.assert_not_called()


# --- service: one transaction ----------------------------------------------------------------------------------------


def _save(annots, sections=True):
    schema = {"xml": "<xfdf/>", "redactionlayerid": LAYER}
    if sections:
        schema["sections"] = {"foiministryrequestid": 1}
    svc = annotationservice()
    with patch.object(annotationservice, "_annotationservice__extractannotfromxml", return_value=annots):
        return svc.saveannotation(schema, USER)


OK = DefaultMethodResult(True, "ok", "a,b")


def test_successful_save_deletes_replaced_annotations_and_commits_once(session):
    with patch.object(Annotation, "saveannotations", return_value=OK), patch.object(
        AnnotationSection, "savesections", return_value=OK
    ), patch.object(Annotation, "bulkdeleteannotations", return_value=OK) as delete, patch.object(
        AnnotationSection, "bulkdeletesections", return_value=OK
    ) as deletesections:
        result = _save([_annot("a"), _annot("b", existingid="replaced")])

    assert result.success is True
    delete.assert_called_once_with(["replaced"], LAYER, USER)
    deletesections.assert_called_once_with(["replaced"], LAYER, USER)
    session.commit.assert_called_once()
    session.rollback.assert_not_called()


def test_failed_annotation_save_rolls_back_and_deletes_nothing(session):
    with patch.object(Annotation, "saveannotations", side_effect=RuntimeError("insert failed")), patch.object(
        AnnotationSection, "savesections"
    ) as savesections, patch.object(Annotation, "bulkdeleteannotations") as delete:
        result = _save([_annot("a"), _annot("b", existingid="replaced")])

    assert result.success is False
    savesections.assert_not_called()
    delete.assert_not_called()
    session.commit.assert_not_called()
    session.rollback.assert_called_once()


def test_failed_section_save_rolls_back_annotations_and_deletes_nothing(session):
    with patch.object(Annotation, "saveannotations", return_value=OK), patch.object(
        AnnotationSection, "savesections", side_effect=RuntimeError("insert failed")
    ), patch.object(Annotation, "bulkdeleteannotations") as delete:
        result = _save([_annot("a"), _annot("b", existingid="replaced")])

    assert result.success is False
    delete.assert_not_called()
    session.commit.assert_not_called()
    session.rollback.assert_called_once()


def test_rejected_batch_rolls_back_and_deletes_nothing(session):
    rejected = DefaultMethodResult(False, "Invalid Annotation Request", -1)
    with patch.object(Annotation, "saveannotations", return_value=rejected), patch.object(
        Annotation, "bulkdeleteannotations"
    ) as delete:
        result = _save([_annot("a", existingid="replaced")], sections=False)

    assert result.success is False
    delete.assert_not_called()
    session.commit.assert_not_called()
    session.rollback.assert_called_once()


def test_failed_replacement_delete_rolls_back_the_save(session):
    with patch.object(Annotation, "saveannotations", return_value=OK), patch.object(
        Annotation, "bulkdeleteannotations", side_effect=RuntimeError("update failed")
    ):
        result = _save([_annot("a", existingid="replaced")], sections=False)

    assert result.success is False
    session.commit.assert_not_called()
    session.rollback.assert_called_once()
