import os
import json
from typing import List, Optional, Union

class Node:
    def __init__(self, is_leaf: bool = False):
        self.is_leaf = is_leaf
        self.keys = []
        self.parent = None

class InternalNode(Node):
    def __init__(self):
        super().__init__(False)
        self.children = []

class LeafNode(Node):
    def __init__(self):
        super().__init__(True)
        self.filename = None
        self.next_leaf = None


class BPlusTree:
    def __init__(self, t: int = 2):
        self.t = t
        self.root = None
        self.leaf_nodes = []

    def _find_leaf(self, key: int) -> LeafNode:
        if not self.root:
            return None

        node = self.root
        while not node.is_leaf:
            idx = 0
            while idx < len(node.keys) and key >= node.keys[idx]:
                idx += 1
            node = node.children[idx]

        return node

    def insert(self, key: int, data: dict, file_manager):
        if not self.root:
            leaf = LeafNode()
            leaf.filename = file_manager.create_leaf_file([(key, data)])
            self.root = leaf
            self.leaf_nodes.append(leaf)
            return

        leaf = self._find_leaf(key)
        success = file_manager.add_to_leaf_file(leaf.filename, key, data)

        if success:
            leaf.keys.append(key)
            leaf.keys.sort()
            if len(leaf.keys) > 2 * self.t:
                self._split_leaf(leaf, file_manager)

    def _split_leaf(self, leaf: LeafNode, file_manager):
        mid = len(leaf.keys) // 2
        left_keys = leaf.keys[:mid]
        right_keys = leaf.keys[mid:]

        all_data = file_manager.read_leaf_file(leaf.filename)
        left_data = [(k, v) for k, v in all_data if k in left_keys]
        right_data = [(k, v) for k, v in all_data if k in right_keys]

        left_leaf = LeafNode()
        left_leaf.keys = left_keys
        left_leaf.filename = file_manager.create_leaf_file(left_data)

        right_leaf = LeafNode()
        right_leaf.keys = right_keys
        right_leaf.filename = file_manager.create_leaf_file(right_data)

        left_leaf.next_leaf = right_leaf
        if leaf.next_leaf:
            right_leaf.next_leaf = leaf.next_leaf

        self._replace_leaf_in_parent(leaf, left_leaf, right_leaf, right_keys[0])
        file_manager.delete_leaf_file(leaf.filename)
        self.leaf_nodes.remove(leaf)
        self.leaf_nodes.extend([left_leaf, right_leaf])

    def _replace_leaf_in_parent(self, old_leaf: LeafNode, left: LeafNode,
                                right: LeafNode, split_key: int):
        if old_leaf == self.root:
            new_root = InternalNode()
            new_root.keys = [split_key]
            new_root.children = [left, right]
            self.root = new_root
            left.parent = new_root
            right.parent = new_root

    def search(self, key: int) -> Optional[str]:
        leaf = self._find_leaf(key)
        return leaf.filename if leaf and key in leaf.keys else None

    def get_all_leaves(self) -> List[LeafNode]:
        return self.leaf_nodes