from typing import Dict, List, Set, Tuple, Union
from decimal import Decimal
import logging
from models.domain import Promotion, DiscountApplied, round_decimal, CartItem
from strategies.promotion_strategy import PromotionStrategyFactory
from models.errors import InvalidPromotionError
from services.catalog_service import CatalogService


logger = logging.getLogger(__name__)


class PromotionOptimizer:
    """Finds optimal promotion combinations using intelligent algorithm selection"""
    
    def __init__(self):
        self.strategy_factory = PromotionStrategyFactory()
        # assignment says "search space is small" so let's see what that means
        self.max_promotions = 10  # arbitrary limit to prevent explosion
        self.catalog_service = CatalogService()
        
        # debug mode (configurable)
        self.debug = False
    
    def find_optimal_promotions(
        self,
        promotions: List[Promotion],
        cart_items: Union[List[CartItem], Dict[str, int]],
        subtotal: Decimal
    ) -> Tuple[List[Promotion], Decimal, List[str]]:
        """Main entry point - automatically selects best algorithm"""
        if not promotions:
            return [], Decimal('0'), []
        
        # Handle both CartItem list and cart dict
        if isinstance(cart_items, list):
            cart_dict = {item.sku: item.qty for item in cart_items}
        else:
            cart_dict = cart_items
        
        if self.debug:
            print(f"DEBUG: Looking at {len(promotions)} promotions")
            print(f"DEBUG: Cart has {len(cart_dict)} items, total ${subtotal}")
        
        # assignment says "search space is small" - let's see how small
        total_combinations = 2 ** len(promotions)
        if self.debug:
            print(f"DEBUG: Total possible combinations: {total_combinations}")
            if total_combinations > 1000:
                print(f"DEBUG: WARNING - this might be slow!")
        
        # find valid combinations first
        valid_combinations = self._find_valid_combinations(promotions, cart_dict, subtotal)
        
        if self.debug:
            print(f"DEBUG: Found {len(valid_combinations)} valid combinations")
        
        if not valid_combinations:
            return [], Decimal('0'), []
        
        # now find the best one
        best_combo, total_discount, explanations = self._find_best_combination(valid_combinations, cart_dict, subtotal)
        
        if self.debug:
            print(f"DEBUG: Best combo: {[p.id for p in best_combo]}, saves ${total_discount}")
        
        return best_combo, total_discount, explanations
    
    def _find_valid_combinations(
        self,
        promotions: List[Promotion],
        cart_items: Dict[str, int],
        subtotal: Decimal
    ) -> List[List[Promotion]]:
        """Find all valid promo combos - intelligently selects algorithm"""
        n = len(promotions)
        
        # Key insight: Choose algorithm based on problem size
        # Small sets: bitmask is efficient and simple
        # Large sets: DFS with pruning is better
        if n <= 6:
            # Bitmask for small sets (2⁶ = 64 combinations is manageable)
            if self.debug:
                print(f"DEBUG: Using BITMASK for {n} promotions (≤6)")
            return self._find_valid_combinations_bitmask(promotions, cart_items, subtotal)
        else:
            # Iterative DFS for larger sets (better pruning, no recursion overhead)
            if self.debug:
                print(f"DEBUG: Using ITERATIVE DFS for {n} promotions (>6)")
            return self._find_valid_combinations_dfs(promotions, cart_items, subtotal)
    
    def _find_valid_combinations_bitmask(
        self,
        promotions: List[Promotion],
        cart_items: Dict[str, int],
        subtotal: Decimal
    ) -> List[List[Promotion]]:
        """Bitmask approach - systematic generation for small sets"""
        valid_combinations = []
        n = len(promotions)
        
        # Generate all combinations using bit manipulation
        for mask in range(1 << n):
            combination = []
            for i in range(n):
                if mask & (1 << i):
                    combination.append(promotions[i])
            
            # Pruning: skip invalid combinations early
            if self._is_valid_combination(combination, cart_items, subtotal):
                valid_combinations.append(combination)
        
        return valid_combinations
    
    def _find_valid_combinations_dfs(
        self,
        promotions: List[Promotion],
        cart_items: Dict[str, int],
        subtotal: Decimal
    ) -> List[List[Promotion]]:
        """Iterative DFS approach - intelligent pruning for large sets"""
        valid_combinations = []
        n = len(promotions)
        
        # Stack stores: (index, current_combination, current_mask)
        stack = [(0, [], 0)]
        
        while stack:
            index, current_combination, current_mask = stack.pop()
            
            # Base case: we've considered all promotions
            if index == n:
                if current_combination:  # Don't add empty combination
                    valid_combinations.append(current_combination[:])
                continue
            
            # Pruning: check if current combination is still valid
            if current_combination and not self._is_valid_combination(current_combination, cart_items, subtotal):
                continue  # Skip this path - it's invalid
            
            # Option 1: Don't include current promotion
            stack.append((index + 1, current_combination, current_mask))
            
            # Option 2: Include current promotion (if valid)
            promotion = promotions[index]
            new_combination = current_combination + [promotion]
            
            # Early pruning: check if adding this promotion makes combination invalid
            if self._is_valid_combination(new_combination, cart_items, subtotal):
                stack.append((index + 1, new_combination, current_mask | (1 << index)))
        
        return valid_combinations
    
    def _is_valid_combination(
        self,
        promotions: List[Promotion],
        cart_items: Dict[str, int],
        subtotal: Decimal
    ) -> bool:
        """Check if promo combo is valid - assignment wants pruning here"""
        if not promotions:
            return True
        
        # assignment mentions "mutual exclusion" - check exclusion groups
        exclusion_groups: Set[str] = set()
        for promo in promotions:
            if promo.exclusion_group:
                if promo.exclusion_group in exclusion_groups:
                    if self.debug:
                        print(f"DEBUG: Skipping combo - exclusion conflict in {promo.exclusion_group}")
                    return False  # can't use two from same exclusion group
                exclusion_groups.add(promo.exclusion_group)
        
        # assignment mentions "eligibility" - check min_cart_total
        for promo in promotions:
            strategy = self.strategy_factory.get_strategy(promo.type)
            can_apply = strategy.can_apply(promo, cart_items, subtotal)
            
            if not can_apply:
                if self.debug:
                    print(f"DEBUG: Skipping combo - {promo.id} can't apply")
                return False
        
        return True
    
    def _find_best_combination(
        self,
        combinations: List[List[Promotion]],
        cart_items: Dict[str, int],
        subtotal: Decimal
    ) -> Tuple[List[Promotion], Decimal, List[str]]:
        """Find best combo - assignment wants lexicographic ordering"""
        if not combinations:
            return [], Decimal('0'), []
        
        best_combination = []
        best_total = subtotal
        best_explanations = []
        
        if self.debug:
            print(f"DEBUG: Evaluating {len(combinations)} combinations")
        
        for i, combination in enumerate(combinations):
            # apply promotions and see what we get
            final_total, explanations = self._apply_promotions(combination, cart_items, subtotal)
            
            if self.debug:
                print(f"DEBUG: Combo {i}: {[p.id for p in combination]} -> ${final_total}")
            
            # assignment wants: minimize total, then fewer promos, then lexicographic
            if self._is_better_combination(combination, final_total, best_combination, best_total):
                best_combination = combination
                best_total = final_total
                best_explanations = explanations
                
                if self.debug:
                    print(f"DEBUG: New best: {[p.id for p in combination]} -> ${final_total}")
        
        # calculate how much we saved
        total_discount = subtotal - best_total
        
        return best_combination, total_discount, best_explanations
    
    def _apply_promotions(
        self,
        promotions: List[Promotion],
        cart_items: Dict[str, int],
        subtotal: Decimal
    ) -> Tuple[Decimal, List[str]]:
        """Apply promotions step by step - assignment order matters"""
        current_cart = cart_items.copy()
        current_total = subtotal
        explanations = []
        
        if self.debug:
            print(f"DEBUG: Applying {len(promotions)} promotions")
        
        # assignment says: subtotal -> bxgy -> percent_off/fixed_off -> tax
        # so do BXGY first (they change quantities)
        bxgy_promotions = [p for p in promotions if p.type == 'bxgy']
        if bxgy_promotions:
            if self.debug:
                print(f"DEBUG: Processing {len(bxgy_promotions)} BXGY promotions first")
            
            for promo in bxgy_promotions:
                strategy = self.strategy_factory.get_strategy(promo.type)
                _, updated_cart, explanation = strategy.apply(promo, current_cart, current_total)
                current_cart = updated_cart
                if explanation:
                    explanations.append(explanation)
            
            # recalculate subtotal after BXGY effects
            # this is important - BXGY changes what we charge for
            new_subtotal = Decimal('0')
            for sku, qty in current_cart.items():
                try:
                    price = self.catalog_service.get_product_price(sku)
                except Exception as e:
                    if self.debug:
                        print(f"DEBUG: Failed to get price for {sku}: {e}")
                    price = Decimal('0')
                
                new_subtotal += price * qty
            
            current_total = new_subtotal
            
            if self.debug:
                print(f"DEBUG: After BXGY: subtotal changed from ${subtotal} to ${current_total}")
        
        # now do percentage and fixed amount promotions
        other_promotions = [p for p in promotions if p.type in ['percent_off', 'fixed_off']]
        if other_promotions:
            if self.debug:
                print(f"DEBUG: Processing {len(other_promotions)} other promotions")
            
            for promo in other_promotions:
                strategy = self.strategy_factory.get_strategy(promo.type)
                discount_amount, _, explanation = strategy.apply(promo, current_cart, current_total)
                current_total -= discount_amount
                if explanation:
                    explanations.append(explanation)
                
                if self.debug:
                    print(f"DEBUG: Applied {promo.id}: -${discount_amount}, total now ${current_total}")
        
        return current_total, explanations
    
    def _is_better_combination(
        self,
        new_combination: List[Promotion],
        new_total: Decimal,
        current_combination: List[Promotion],
        current_total: Decimal
    ) -> bool:
        """
        Used lexicographic ordering:
        1. Lower total cost (primary)
        2. Fewer promotions (tie-breaker 1)
        3. Lexicographically smaller promo IDs (tie-breaker 2)
        """
        # primary: lower total cost
        if new_total < current_total:
            return True
        elif new_total > current_total:
            return False
        
        # tie-breaker 1: fewer promotions
        if len(new_combination) < len(current_combination):
            return True
        elif len(new_combination) > len(current_combination):
            return False
        
        # tie-breaker 2: lexicographically smaller promo IDs
        new_ids = sorted([p.id for p in new_combination])
        current_ids = sorted([p.id for p in current_combination])
        
        return new_ids < current_ids
