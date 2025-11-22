
import random as rd
from itertools import combinations
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

class Card :
    def __init__(self, rank, suit):
        self.rank = rank
        self.suit = suit
        
    def __repr__(self):
        return f"{self.rank} of {self.suit}"
    
class Deck : 
    def __init__(self):
        ranks = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
        suits = ['Hearts', 'Diamonds', 'Spades', 'Clubs']
        self.cards = [Card(rank, suit) for rank in ranks for suit in suits]
        
    def shuffle(self):
        rd.shuffle(self.cards)
        
    def deal(self, num=1):
        return [self.cards.pop() for _ in range(num)]
    
class Player : 
    def __init__(self, name, chips=1000, behavior='random'):
        self.name = name
        self.chips = chips
        self.hand = []
        self.in_game = True
        self.behavior = behavior
        self.current_bet = 0
        
    def show_hand(self):
        return f"{self.name} : {' '.join([str(card) for card in self.hand])}"
        
    def receive_cards(self, cards):
        self.hand.extend(cards)
        
    def make_decision(self, current_bet, min_raise=10):
        
        # If the player does not have enough chips, he has to fold
        if self.chips < current_bet:
            self.fold()
            return 'fold'
        
        # If the player is not in the game, he automatically folds
        if not self.in_game:
            return 'fold'
        decision=None
        
        #Agressive behavior
        if self.behavior == 'aggressive':
            if current_bet == 0 or rd.random() > 0.4:
                decision = 'raise'
            else:
                decision = 'call'

        #Passive behavior
        elif self.behavior == 'passive':
            if current_bet == 0 or rd.random() > 0.8:
                decision = 'call'
            else:
                decision = 'fold'
        
        #Random behavior
        else:
            decision = rd.choice(['call', 'raise', 'fold'])
                                      
        if decision == 'call':
            self.call(current_bet)
        elif decision == 'raise':
            raise_amount = current_bet + min_raise
            if self.chips >= raise_amount:
                self.raise_bet(raise_amount)
            else : 
                self.all_in()
            self.raise_bet(current_bet)
        elif decision == 'fold':
            self.fold()
            
        return decision
    
    def call(self, current_bet):
        amount = current_bet - self.current_bet
        if amount <= self.chips:
            self.chips -= amount
            self.current_bet = current_bet
            print(f"{self.name} also bets {current_bet}.")
        else:
            self.all_in()
            
    def raise_bet(self, current_bet):
        raise_amount = current_bet + rd.randint(1,50)
        if raise_amount <= self.chips:
            self.chips -= (raise_amount - self.current_bet)
            self.current_bet = raise_amount
            print(f"{self.name} bets more at {raise_amount}.")
            
        else:
            self.call(current_bet)
            
    def fold(self):
        self.in_game = False
        print(f"{self.name} folds.")
        
    def all_in(self):
        print(f"{self.name} bets all his ({self.chips}).")
        self.current_bet += self.chips
        self.chips = 0
        
class PokerGame :
    def __init__(self, players):
        self.players = players
        self.deck = Deck()
        self.deck.shuffle()
        self.public_cards = []
        self.pot =0
        self.dealer_position = 0 #Dealer position changes each round
        
    def set_blinds(self, small_blind=5, big_blind=10):
        print("\n--- Blinds Raisings ---")
        small_blind_player = self.players[(self.dealer_position + 1) %len(self.players)]
        big_blind_player = self.players[(self.dealer_position + 2) %len(self.players)]
        
        small_blind_player.current_bet = small_blind
        small_blind_player.chips -= small_blind
        big_blind_player.current_bet = big_blind
        big_blind_player.chips -= big_blind
        
        self.pot += small_blind + big_blind
        
        print(f"{small_blind_player.name} bets his small blind ({small_blind}).")
        print(f"{big_blind_player.name} bets his big blind ({big_blind}).")
        
    def deal_private_cards(self):
        print("n--- Dealing of the private cards ---")
        for player in self.players:
            player.receive_cards(self.deck.deal(2))
            print(player.show_hand())
            
    def play_betting_round(self, starting_position=0) : 
        print("\n--- Beginning of a betting roud ---")
        
        current_bet = max(player.current_bet for player in self.players if player.in_game)
        betting_order = self.players[starting_position:] + self.players[:starting_position]
    
        for player in betting_order:
            if player.in_game:
                decision = player.make_decision(current_bet)
                if decision == 'call' or decision == 'raise' : 
                    self.pot += player.current_bet
                elif decision == 'fold':
                    #Check if there is only a single player left in the game
                    remaining_players = [p for p in self.players if p.in_game]
                    if len(remaining_players)==1:
                        print(f"\n ALl of the other players have folded. {remaining_players[0].name} wins the pot of {self.pot}")
                        remaining_players[0].chips += self.pot
                        return 'winner_declared'
                    
        print(f" Total bet in the pot : {self.pot}")
        self.equal_bets()
        
    def equal_bets(self):
        max_bet = max(player.current_bet for player in self.players if player.in_game)
        for player in self.players:
            if player.in_game and player.current_bet < max_bet : 
                difference = max_bet - player.current_bet
                if player.chips >= difference:
                    player.chips -= difference
                    player.current_bet = max_bet
                    self.pot += difference
                    print(f"{player.name} has followed the raising bet to {max_bet}.")
                else : 
                    player.fold()
    
    def change_dealer(self):
        self.dealer_position = (self.dealer_position +1) %len(self.players)
        
    def reveal_hands(self):
        print("\n--- Hands reveal : ---")
        for player in self.players:
            if player.in_game:
                print(player.show_hand())
            
    def deal_flop(self):
        # Dealing of first 3 public cards - Flop Round
        self.public_cards.extend(self.deck.deal(3))
        print("Flop Round : ", self.public_cards)
        print("\n--- Flop Round ---")
        print(f" Public cards : {self.public_cards}")
        
        
    def deal_turn(self):
        # Dealing of the next public card - Turn Round
        self.public_cards.extend(self.deck.deal(1))
        print("Turn Round : ", self.public_cards)
        print("\n--- Turn Round ---")
        print(f" Public cards : {self.public_cards}")
        
        
    def deal_river(self):
        # Dealing of the next public card - River Round
        self.public_cards.extend(self.deck.deal(1))
        print("River Round : ", self.public_cards)
        print("\n--- River Round ---")
        print(f" Public cards : {self.public_cards}")
        
            
    def play_round(self):
        self.set_blinds()
        self.deal_private_cards()
        
        if self.play_betting_round(starting_position=(self.dealer_position +3) % len(self.players)) == 'winner_declared':
            return
        print("Game after the 1st dealing round")
        
        self.deal_flop()
        print("Game after the flop round")
        
        if self.play_betting_round(starting_position=(self.dealer_position + 1) % len(self.players)) == 'winner_declared':
            return
        
        self.deal_turn()
        if self.play_betting_round(starting_position=(self.dealer_position + 1) % len(self.players)) == 'winner_declared':
            return
        print("Game after the turn round")
        
        self.deal_river()
        if self.play_betting_round(starting_position=(self.dealer_position + 1) % len(self.players)) == 'winner_declared':
            return
        print("Game after the river round")

        self.reveal_hands()
        
        winner=self.determine_winner()
        print("The winner is :", winner.name, "with the hand : ", winner.best_hand)
        winner.chips += self.pot
        
        side_pots = self.handle_side_pots()
        
        # Determination of the winner for eah secondary pot
        for i, pot in enumerate(side_pots):
            winner = self.determine_winner()
            print(f"The winner of the secondary pot {i+1} is : {winner.name} with the hand : {winner.best_hand}")
            winner.chips += pot
        
        self.change_dealer()
        
        
    def determine_winner(self):
        best_rank = -1
        winner = None
        
        for player in self.players :
            if not player.in_game:
                continue
            
            best_hand, rank = evaluate_hand(player.hand, self.public_cards)
            player.best_hand = best_hand
            player.rank = rank
            if rank > best_rank:
                best_rank = rank
                winner = player
            elif rank ==best_rank:
                comparison_result = compare_same_rank_hands(player.best_hand, winner.best_hand, rank)
                if comparison_result == 1:
                    winner = player
        return winner

    def handle_side_pots(self):
        
        # Creation of secondary pots to handle all-ins
        side_pots = []
        players_in_all_in = [player for player in self.players if player.in_game and player.current_bet > 0]
        players_in_all_in.sort(key=lambda x: x.current_bet)
        
        while players_in_all_in:
            min_bet = players_in_all_in[0].current_bet
            side_pot = sum(min_bet for player in players_in_all_in)
            side_pots.append(side_pot)
            for player in players_in_all_in:
                player.current_bet -= min_bet
                if player.current_bet ==0:
                    players_in_all_in.remove(player)
                    
        return side_pots

                
def card_value(card) : 
    values = {'2' : 2, '3' : 3, '4':4, '5':5, '6':6, '7':7, '8':8, '9':9, '10':10, 'J':11, 'Q':12, 'K':13, 'A':14}
    return values[card.rank]

def evaluate_hand(hand, public_cards):
    all_cards = hand+public_cards
    best_hand = None
    best_rank = -1
    
    # Generate all 5 cards combinations
    for combo in combinations(all_cards, 5): 
        rank = evaluate_combo(combo)
        if rank > best_rank : 
            best_rank = rank
            best_hand = combo
    return best_hand, best_rank

def evaluate_combo(combo) : 
    sorted_combo = sorted(combo, key = card_value, reverse = True)
    ranks = [card.rank for card in sorted_combo]
    suits = [card.suit for card in sorted_combo]
    rank_count = {rank: ranks.count(rank) for rank in set(ranks)}
    
    # FLush royale quinte
    if all(card.suit==sorted_combo[0].suit for card in sorted_combo) and ranks ==['A', 'K', 'Q', 'J', '10']:
        return 10

    # Straight flush
    if all(card.suit == sorted_combo[0].suit for card in sorted_combo) and (all(card_value(sorted_combo[i] - card_value(sorted_combo[i+1]) ==1)) for i in range(len(sorted_combo) - 1)):
        return 9
    
    #4 of a kind
    if 4 in rank_count.values():
        return 8
    
    # Full house
    if 3 in rank_count.values() and 2 in rank_count.values():
        return 7 #Full house
    
    # Flush verification (color)
    if all(card.suit == sorted_combo[0].suit for card in sorted_combo):
        return 6 
    
    # Straight combination 
    if all(card_value(sorted_combo[i]) - card_value(sorted_combo[i + 1]) == 1 for i in range(len(sorted_combo) - 1)):
        return 5 
    
    # Three of a kind
    if 3 in rank_count.values():
        return 4 #3 of a kind
    
    # 2 of a kind
    if list(rank_count.values()).count(2)==2:
        return 3 #2 of a kind
    
    # 2 of a kind
    if 2 in rank_count.values():
        return 2
    
    # Highest card
    return 1 

def compare_hands(hand1, hand2):
    hand1_sorted = sorted(hand1, key = card_value, reverse=True)
    hand2_sorted = sorted(hand2, key = card_value, reverse=True)
    
    for card1, card2 in zip(hand1_sorted, hand2_sorted):
        # Hand 1 wins
        if card_value(card1) > card_value(card2) : 
            return 1
        # Hand 2 wins
        elif card_value(card1) >card_value(card2):
            return -1
        else:
            return 0
    
def compare_same_rank_hands(hand1, hand2, hand_rank):
    if hand_rank in [2,3,4,7,8]: # 2 of a kinf, 2 pairs of 2 of a kind, 3 of a kind, full house, 4 of a kind
        ranks1 = [card.rank for card in hand1]
        ranks2 = [card.rank for card in hand2]
        
        # Frequency of each rank
        rank_count1 = {rank: ranks1.count(rank) for rank in set(ranks1)}
        rank_count2 = {rank: ranks2.count(rank) for rank in set(ranks2)}
        
        # Find the key cards and compare them
        key_card1 = max([card for card in hand1 if rank_count1[card.rank]>1], key=card_value)
        key_card2 = max([card for card in hand2 if rank_count2[card.rank]>1], key=card_value)
        
        if card_value(key_card1) > card_value(key_card2):
            return 1
        elif card_value(key_card1) < card_value(key_card2):
            return -1

    # Comparaison des kicker cards
    return compare_hands(hand1, hand2)
        
players = [
    Player('Sacha', chips =1000, behavior='random'),
    Player('Max', chips=1000, behavior='aggressive'),
    Player('Manish', chips=1000, behavior='passive')
    ]
game = PokerGame(players)
game.play_round()
        
    
    
    
    
    
    


    
    
    
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        