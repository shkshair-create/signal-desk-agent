"""Offline slot inventory. Use returns an effect ID for the game to apply."""
from dataclasses import dataclass




@dataclass(frozen=True)
class Item:
    key: str
    max_stack: int = 1
    effect: str = None
    equip_slot: str = None


    def __post_init__(self):
        if not self.key or type(self.max_stack) is not int or self.max_stack < 1:
            raise ValueError('Item needs a key and positive integer stack limit')
        if self.equip_slot and (self.effect or self.max_stack != 1):
            raise ValueError('Equipment is non-stackable and not consumable')




@dataclass(frozen=True)
class Stack:
    item: Item
    quantity: int




class Inventory:
    def __init__(self, capacity):
        if type(capacity) is not int or capacity < 1:
            raise ValueError('Expected positive integer capacity')
        self._slots = [None] * capacity
        self._equipped = {}


    @property
    def slots(self):
        return tuple(self._slots)


    @property
    def equipped(self):
        return dict(self._equipped)


    def pickup(self, item, quantity=1):
        """Fill existing stacks first; return the quantity that did not fit."""
        if type(quantity) is not int or quantity < 1:
            raise ValueError('Expected positive integer quantity')
        for empty in (False, True):
            for i, stack in enumerate(self._slots):
                if not quantity:
                    return 0
                if empty and stack is None:
                    count = 0
                elif not empty and stack and stack.item == item:
                    count = stack.quantity
                else:
                    continue
                take = min(quantity, item.max_stack - count)
                self._slots[i] = Stack(item, count + take)
                quantity -= take
        return quantity


    def _at(self, index):
        if not 0 <= index < len(self._slots):
            raise IndexError('Invalid inventory slot')
        return self._slots[index]


    def use(self, index):
        stack = self._at(index)
        if not stack or stack.item.effect is None:
            return None
        self._slots[index] = Stack(stack.item, stack.quantity - 1) if stack.quantity > 1 else None
        return stack.item.effect


    def equip(self, index):
        stack = self._at(index)
        if not stack or not stack.item.equip_slot:
            return False
        key = stack.item.equip_slot
        previous = self._equipped.get(key)
        self._equipped[key] = stack.item
        self._slots[index] = Stack(previous, 1) if previous else None
        return True


    def unequip(self, key):
        if key not in self._equipped or None not in self._slots:
            return False
        self._slots[self._slots.index(None)] = Stack(self._equipped.pop(key), 1)
        return True




if __name__ == '__main__':
    bag = Inventory(2)
    potion = Item('potion', 3, effect='heal')
    assert bag.pickup(potion, 7) == 1
    assert all(bag.use(1) == 'heal' for _ in range(3))
    boots = Item('boots', equip_slot='feet')
    assert bag.pickup(boots) == 0 and bag.equip(1)
    assert bag.equipped['feet'] == boots and bag.unequip('feet')


class WeightedInventory(Inventory):
    """Optional weight limit including equipped items; absent weights are zero."""
    def __init__(self, capacity, limit, weights):
        from math import isfinite
        super().__init__(capacity)
        self.weights = dict(weights)
        if not isfinite(limit) or limit < 0 or any(not isfinite(w) or w < 0 for w in self.weights.values()):
            raise ValueError('Invalid weight limit or item weight')
        self.limit = limit

    @property
    def weight(self):
        return sum(self.weights.get(s.item.key,0)*s.quantity for s in self._slots if s) + sum(
            self.weights.get(item.key,0) for item in self._equipped.values())

    def pickup(self,item,quantity=1):
        if type(quantity) is not int or quantity < 1:
            raise ValueError('Expected positive integer quantity')
        unit = self.weights.get(item.key,0)
        room = max(0,self.limit-self.weight)
        allowed = quantity if unit == 0 or room >= quantity*unit else int(room/unit)
        return quantity-allowed+(super().pickup(item,allowed) if allowed else 0)

    def craft(self, ingredients, output, quantity=1):
        """Consume a mapping of item keys to counts only if all output fits."""
        if not ingredients or any(type(n) is not int or n < 1 for n in ingredients.values()):
            raise ValueError('Expected positive ingredient quantities')
        original = self._slots[:]
        try:
            for key,count in ingredients.items():
                for i,stack in enumerate(self._slots):
                    if stack and stack.item.key == key:
                        take = min(count,stack.quantity)
                        left = stack.quantity-take
                        self._slots[i] = Stack(stack.item,left) if left else None
                        count -= take
                        if not count:
                            break
                if count:
                    self._slots = original
                    return False
            if self.pickup(output,quantity):
                self._slots = original
                return False
        except Exception:
            self._slots = original
            raise
        return True


if __name__ == '__main__':
    bag = WeightedInventory(2,3,{'ore':1,'bar':2})
    ore,bar = Item('ore',5),Item('bar',5)
    assert bag.pickup(ore,4) == 1
    assert not bag.craft({'ore':1},bar) and bag.weight == 3
    assert bag.craft({'ore':2},bar) and bag.weight == 3
