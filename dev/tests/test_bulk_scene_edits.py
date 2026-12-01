"""Bulk IDE edits preserve unrelated bits and normal-free mesh reads."""
import contextlib
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from inu_max.adapter import selection as S, scene_read as SR


class BulkEditTests(unittest.TestCase):
    def test_flag_toggle_preserves_individual_bits_and_excludes_collision(self):
        a = {'ide_flags': 8}
        b = {'ide_flags': 32}
        col = {'type': 'COL', 'ide_flags': 64}
        with patch.object(S, 'selected_meshes', return_value=[a, b, col]), \
             patch.object(S, 'get_prop', side_effect=lambda n, k, d: n.get(k, d)), \
             patch.object(S, 'set_prop', side_effect=lambda ns, k, v: [n.update({k: v}) for n in ns]), \
             patch.object(S, 'undo_block', side_effect=lambda _: contextlib.nullcontext()):
            S.edit_ide_flags(a, True, bit=4)
            self.assertEqual([n['ide_flags'] for n in (a, b, col)], [12, 36, 64])
            S.edit_ide_flags(a, False, bit=4)
            self.assertEqual([n['ide_flags'] for n in (a, b, col)], [8, 32, 64])

    def test_mesh_without_normals_keeps_faces_and_channels(self):
        calls = []
        data = [[0,0,0, 1,0,0, 0,1,0], [1,2,3], [1], [],
                [0,0,0, 1,0,0, 0,1,0], [1,2,3]] + [None] * 8
        def read(node, **kwargs):
            calls.append(kwargs)
            return data
        with patch.object(SR, '_ensure'), patch.object(SR, '_rt', return_value=SimpleNamespace(inuMeshData=read)):
            mesh = SR.mesh_data(object(), read_normals=False)
        self.assertEqual(calls, [{'readNormals': False}])
        self.assertEqual(mesh.faces, [(0,1,2)])
        self.assertEqual(len(mesh.verts), 3)
        self.assertEqual(mesh.normals, [])
        self.assertEqual(mesh.uv1[1], [(0,1,2)])

    def test_ped_pipeline_still_requests_normals(self):
        from inu_max.ops import dff_export as E
        from unittest.mock import Mock
        sr = SimpleNamespace(frame_kind=lambda _: 'MESH',
                             local_tm=lambda *a: ((1,0,0),(0,1,0),(0,0,1),(0,0,0)),
                             flags=lambda _: {'export_normals': False},
                             mesh_data=Mock(return_value=SimpleNamespace()),
                             materials_and_ids=lambda *a: [])
        sel = SimpleNamespace(get_prop=lambda n, k, d: d)
        for pipeline, expected in [('NONE', False), ('PED', True)]:
            with self.subTest(pipeline=pipeline), patch.object(E, '_sr', return_value=sr), \
                 patch.object(E, '_sel', return_value=sel):
                obj = Mock(name='model')
                obj.name = 'model'
                E._node(obj, None, -1, pipeline)
                sr.mesh_data.assert_called_with(obj, read_normals=expected)
