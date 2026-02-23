import importlib
import sys
import types
import unittest
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


# macOS/리눅스 테스트 환경에서도 src.service import가 되도록
# pyhwpx 모듈을 테스트용 더미 모듈로 먼저 주입한다.
fake_pyhwpx = types.ModuleType("pyhwpx")


class _DummyHwp:
    pass


fake_pyhwpx.Hwp = _DummyHwp
sys.modules["pyhwpx"] = fake_pyhwpx

service_module = importlib.import_module("src.service")
HwpSessionService = service_module.HwpSessionService


class FakeDoc:
    def __init__(self, document_id: int, full_name: str = "", modified: bool = False):
        self.DocumentID = document_id
        self.FullName = full_name
        self.Modified = 1 if modified else 0
        self._collection = None
        self._index = -1

    def SetActive_XHwpDocument(self):
        self._collection.active_index = self._index


class FakeXHwpDocuments:
    def __init__(self, docs):
        self._docs = docs
        self.active_index = 0 if docs else None
        self._rebind()

    def _rebind(self):
        for idx, doc in enumerate(self._docs):
            doc._collection = self
            doc._index = idx

    @property
    def Count(self):
        return len(self._docs)

    def __getitem__(self, index):
        return self._docs[index]

    @property
    def Active_XHwpDocument(self):
        if self.active_index is None:
            raise IndexError("No active document")
        return self._docs[self.active_index]

    def Add(self, isTab: bool = False):
        next_id = max([doc.DocumentID for doc in self._docs], default=0) + 1
        doc = FakeDoc(next_id, "", False)
        self._docs.append(doc)
        self.active_index = len(self._docs) - 1
        self._rebind()
        return doc

    def Close(self, isDirty: bool = False):
        if self.Count == 0:
            return True
        self._docs.pop(self.active_index)
        if self.Count == 0:
            self.active_index = None
        elif self.active_index >= self.Count:
            self.active_index = self.Count - 1
        self._rebind()
        return True


class FakeHwp:
    def __init__(self, docs):
        self.XHwpDocuments = FakeXHwpDocuments(docs)
        self.current_page = 1
        self.save_calls = 0

    def get_title(self):
        return "Fake HWP"

    def add_tab(self):
        self.XHwpDocuments.Add(1)
        return True

    def add_doc(self):
        self.XHwpDocuments.Add(0)
        return True

    def save(self):
        self.save_calls += 1
        return True


class TestServiceDocTools(unittest.TestCase):
    def _make_service(self, docs=None):
        if docs is None:
            docs = [
                FakeDoc(101, "C:/work/a.hwp", False),
                FakeDoc(102, "C:/work/b.hwp", True),
            ]
        service = HwpSessionService()
        service._hwp = FakeHwp(docs)
        return service

    def test_list_docs_returns_zero_based_docs(self):
        service = self._make_service()
        result = service.list_docs().to_dict()

        self.assertTrue(result["ok"])
        self.assertEqual(result["data"]["count"], 2)
        self.assertEqual(result["data"]["docs"][0]["index"], 0)
        self.assertEqual(result["data"]["docs"][1]["index"], 1)
        self.assertEqual(result["data"]["docs"][0]["document_id"], 101)
        self.assertEqual(result["data"]["docs"][1]["full_name"], "C:/work/b.hwp")
        self.assertEqual(result["data"]["docs"][0]["is_active"], True)
        self.assertEqual(result["data"]["docs"][1]["is_active"], False)

    def test_switch_doc_success_updates_active(self):
        service = self._make_service()
        result = service.switch_doc(1).to_dict()

        self.assertTrue(result["ok"])
        self.assertEqual(result["data"]["active_document_id"], 102)
        self.assertEqual(result["data"]["active_full_name"], "C:/work/b.hwp")

        docs = service.list_docs().to_dict()["data"]["docs"]
        self.assertEqual(docs[0]["is_active"], False)
        self.assertEqual(docs[1]["is_active"], True)

    def test_switch_doc_out_of_range_returns_error(self):
        service = self._make_service()
        result = service.switch_doc(99).to_dict()

        self.assertFalse(result["ok"])
        self.assertEqual(result["message"], "문서 인덱스 범위 오류")
        self.assertEqual(result["data"]["index"], 99)
        self.assertEqual(result["data"]["count"], 2)

    def test_add_tab_increases_count(self):
        service = self._make_service()
        result = service.add_tab().to_dict()

        self.assertTrue(result["ok"])
        self.assertEqual(result["data"]["count"], 3)
        self.assertEqual(result["data"]["active_full_name"], "")
        self.assertIsNotNone(result["data"]["active_document_id"])

    def test_add_doc_increases_count(self):
        service = self._make_service()
        result = service.add_doc().to_dict()

        self.assertTrue(result["ok"])
        self.assertEqual(result["data"]["count"], 3)
        self.assertEqual(result["data"]["active_full_name"], "")
        self.assertIsNotNone(result["data"]["active_document_id"])

    def test_close_current_without_save(self):
        service = self._make_service()
        result = service.close_current(save=False).to_dict()

        self.assertTrue(result["ok"])
        self.assertEqual(result["data"]["count"], 1)
        self.assertEqual(service._hwp.save_calls, 0)

    def test_close_current_with_save(self):
        service = self._make_service()
        result = service.close_current(save=True).to_dict()

        self.assertTrue(result["ok"])
        self.assertEqual(result["data"]["count"], 1)
        self.assertEqual(service._hwp.save_calls, 1)

    def test_close_current_last_doc_keeps_connected_and_empty_active_name(self):
        service = self._make_service(docs=[FakeDoc(201, "C:/work/only.hwp", False)])
        result = service.close_current(save=False).to_dict()

        self.assertTrue(result["ok"])
        self.assertEqual(result["data"]["count"], 0)
        self.assertEqual(result["data"]["active_document_id"], None)
        self.assertEqual(result["data"]["active_full_name"], "")
        self.assertTrue(result["data"]["connected"])

    def test_doc_methods_raise_runtime_error_when_not_connected(self):
        service = HwpSessionService()

        with self.assertRaises(RuntimeError):
            service.list_docs()
        with self.assertRaises(RuntimeError):
            service.switch_doc(0)
        with self.assertRaises(RuntimeError):
            service.add_tab()
        with self.assertRaises(RuntimeError):
            service.add_doc()
        with self.assertRaises(RuntimeError):
            service.close_current()


if __name__ == "__main__":
    unittest.main()

