class Node:
    def __init__(self, value):
        self.value = value
        self.next = None
 
class LinkedList:
    def __init__(self):
        self.head = None
        self.tail = None
 
    def is_empty(self):
        return self.head is None
 
    def display(self):
        n = self.head
        while n:
            print(f"{n.value} ", end=" ")
            n = n.next
 
    def add(self, value):
        n = Node(value)
        if self.head is None:
            self.head = n
            self.tail = n
        else:
            self.tail.next = n
            self.tail = n
 
    def contains(self, value):
        n = self.head
        while n is not None and n.value != value:
            n = n.next
        return n is not None
 
    def delete(self, value):
        if self.head is None:
            return False
        n = self.head
        if n.value == value:
            if self.head is self.tail:
                self.head = None
                self.tail = None
            else:
                self.head = self.head.next
            return True
        while n.next is not None and n.next.value != value:
            n = n.next
        if n.next is None:
            return False
        if n.next is self.tail:
            self.tail = n
        n.next = n.next.next
        return True
lst = LinkedList()
lst.display()
print(f"Is list empty? {lst.is_empty()}")

print("--- Add Node ---")
lst.add(10)
lst.add(20)
lst.add(30)
lst.add(40)
lst.display()                 # 10 → 20 → 30 → 40
 
print("\n--- Search for Node ---")
print(f"Does list contain 30? {lst.contains(30)}")   # True
print(f"Does list contain 99? {lst.contains(99)}")   # False
 
print("\n--- Delete Node from Middle ---")
lst.delete(20)
lst.display()                 # 10 → 30 → 40
 
print("\n--- Delete Head  ---")
lst.delete(10)
lst.display()                 # 30 → 40
 
print("\n--- Delete Tail  ---")
lst.delete(40)
lst.display()                 # 30
 
print("\n--- Delete last Node Available ---")
lst.delete(30)
lst.display()                 # Empty List 
if--name--=="--main--":
    main()
