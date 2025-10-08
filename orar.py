from __future__ import annotations
import copy
import random
import utils
import sys
from heapq import heappush, heappop

INTERVALE = 'Intervale'
ZILE = 'Zile'
MATERII = 'Materii'
PROFESORI = 'Profesori'
SALI = 'Sali'
CAPACITATE = 'Capacitate'
CONSTRANGERI = 'Constrangeri'

# Calsa singleton care retine datele citite din fisier (inputul)
# pt a putea fi accesat mai usor si global
class Data:
    _instance = None
    _data: dict

    def __init__(self, data: dict):
        if Data._instance is not None:
            raise Exception("This class is a Singleton!")
        Data._instance = self
        Data._data = data

    @staticmethod
    def get_instance():
        if Data._instance is None:
            raise Exception("Instance not initialized!")
        return Data._instance

    @staticmethod
    def get_days() -> dict:
        if Data._instance is None:
            raise Exception("Instance not initialized!")
        return Data._data[ZILE]
    
    @staticmethod
    def get_intervals() -> dict:
        if Data._instance is None:
            raise Exception("Instance not initialized!")
        return Data._data[INTERVALE]
    
    @staticmethod
    def get_classrooms() -> dict:
        if Data._instance is None:
            raise Exception("Instance not initialized!")
        return Data._data[SALI]
    
    @staticmethod
    def get_subjects() -> dict:
        if Data._instance is None:
            raise Exception("Instance not initialized!")
        return Data._data[MATERII]
    
    @staticmethod
    def get_teachers() -> dict:
        if Data._instance is None:
            raise Exception("Instance not initialized!")
        return Data._data[PROFESORI]

# Clasa care reprezinta o stare a problemei
class State:
    def __init__(
        self,
        seed: int | None = None,
        timetable: dict | None = None,
        subjects_coverage: dict | None = None,
        teachers_intervals: dict | None = None,
        hard_conflicts: int | None = None,
        soft_conflicts: int | None = None,
        cost_g: int | None = None
    ) -> None:
        self.seed = seed if seed is not None else random.randint(0, 1000000)
        self.timetable = timetable if timetable is not None else State.generate_timetable()
        self.subjects_coverage = subjects_coverage if subjects_coverage is not None else {subject: 0 for subject in Data.get_subjects()}
        self.teachers_intervals = teachers_intervals if teachers_intervals is not None else {teacher: 0 for teacher in Data.get_teachers()}
        self.hard_conflicts = hard_conflicts if hard_conflicts is not None \
            else len(Data.get_subjects())
        self.soft_conflicts = soft_conflicts if soft_conflicts is not None \
            else 0
        self.cost_g = cost_g if cost_g is not None else 0
        
    def clone(self) -> State:
        '''
        Clonează starea (deep copy)
        '''
        return State(self.get_seed(), copy.deepcopy(self.timetable), copy.deepcopy(self.subjects_coverage), copy.deepcopy(self.teachers_intervals) ,self.hard_conflicts, self.soft_conflicts, self.cost_g)
    
    def add_slot(self, day: str, interval: str, classroom: str, subject: str, teacher) -> State:
        '''
        Construiește o stare vecină în care este alocata o ora intr-un slot liber.
        
        Numărul de conflicte este calculat prin diferența față de starea originală.
        '''
        new_state = self.clone()

        new_state.get_timetable()[day][interval][classroom] = (teacher, subject)

        new_state.get_subjects_coverage()[subject] += Data.get_classrooms()[classroom][CAPACITATE]
        new_state.get_teachers_intervals()[teacher] += 1

        
        for room in Data.get_classrooms():
            if room != classroom and self.timetable[day][interval][room] is not None and self.timetable[day][interval][room][0] == teacher:
                new_state.set_hard_conflicts(new_state.get_hard_conflicts() + 1)

        if new_state.get_subjects_coverage()[subject] >= Data.get_subjects()[subject]:
            new_state.set_hard_conflicts(new_state.get_hard_conflicts() - 1)
        if new_state.get_teachers_intervals()[teacher] > 7:
            new_state.set_hard_conflicts(new_state.get_hard_conflicts() + 1)
        if Data.get_teachers()[teacher][CONSTRANGERI][day] == False:
            new_state.set_soft_conflicts(new_state.get_soft_conflicts() + 1)
        if Data.get_teachers()[teacher][CONSTRANGERI][interval] == False:
            new_state.set_soft_conflicts(new_state.get_soft_conflicts() + 1)

        
        return new_state
    
    @staticmethod
    def generate_timetable() -> dict:
        '''
        Construiește o un orar gol.
        '''
        timetable = {}
        for day in Data.get_days():
            timetable[day] = {}
            for interval in Data.get_intervals():
                timetable[day][interval] = {}
                for classroom in Data.get_classrooms():
                    timetable[day][interval][classroom] = None

        return timetable
   
    def get_hard_conflicts(self) -> int:
        '''
        Întoarce numărul de conflicte hard din această stare.
        '''
        return self.hard_conflicts
    
    def set_hard_conflicts(self, hard_conflicts: int) -> None:
        '''
        Setează numărul de conflicte hard din această stare.
        '''
        self.hard_conflicts = hard_conflicts
    
    def get_soft_conflicts(self) -> int:
        '''
        Întoarce numărul de conflicte soft din această stare.
        '''
        return self.soft_conflicts
    
    def set_soft_conflicts(self, soft_conflicts: int) -> None:
        '''
        Setează numărul de conflicte soft din această stare.
        '''
        self.soft_conflicts = soft_conflicts
    
    def get_seed(self) -> int:
        '''
        Întoarce seed-ul folosit pentru a functia random.
        '''
        return self.seed
    
    
    def get_timetable(self) -> dict:
        '''
        Întoarce orarul.
        '''
        return self.timetable
    
    def get_subjects_coverage(self) -> dict:
        '''
        Întoarce un dictionar cu numărul de elevi acoperiti pentru fiecare materie.
        '''
        return self.subjects_coverage
    
    def get_teachers_intervals(self) -> dict:
        '''
        Întoarce un dictionar cu numărul de intervale acoperite pentru fiecare profesor.
        '''
        return self.teachers_intervals
    
    def compute_heuristic(self) -> int:
        '''
        Calculează euristica pentru această stare.
        '''
        return self.get_hard_conflicts() * 100 + self.get_soft_conflicts()
    
    def is_final(self, subject: str) -> bool:
        '''
        Întoarce True dacă este stare finală (a fost acoperita materia).
        '''
        return self.get_subjects_coverage()[subject] >= Data.get_subjects()[subject]
    
    def get_next_states(self, subject: str) -> list[State]:
        '''
        Întoarce un generator cu toate posibilele stări următoare.
        
        '''
        subject_teachers = [teacher for teacher in Data.get_teachers() if subject in Data.get_teachers()[teacher][MATERII]]
        subject_classrooms = [classroom for classroom in Data.get_classrooms() if subject in Data.get_classrooms()[classroom][MATERII]]

        next_states = [
            self.add_slot(day, interval, classroom, subject, teacher)
            for day in Data.get_days()
            for interval in Data.get_intervals()
            for classroom in subject_classrooms
            for teacher in subject_teachers
            if self.get_timetable()[day][interval][classroom] is None
        ]

        return next_states

    def __lt__(self, other):
        """
        Defineste relatia de ordine intre doua stari.
        """
        return (self.compute_heuristic() + self.get_cost_g()) < (other.compute_heuristic() + other.get_cost_g())
    
    def get_cost_g(self) -> int:
        return self.cost_g
    
    def set_cost_g(self, cost_g: int) -> None:
        self.cost_g = cost_g

# Main function
def main():
    algorithm = sys.argv[1]
    test_file_name = sys.argv[2]

    process_input(algorithm, test_file_name)

# Functie care citeste datele din fisierul de input si apeleaza algoritmul specificat
def process_input(algorithm, test_file_name): 
    input_path = "inputs/" + test_file_name + ".yaml"
    output_path  = "outputs/" + test_file_name + ".txt"

    input_data = utils.read_yaml_file(input_path)
    input_data[INTERVALE] = [string_to_pair(interval) for interval in input_data[utils.INTERVALE]]
    Data(input_data)

    for teacher in Data.get_teachers():
        constrains = {}
        for constr in Data.get_teachers()[teacher][CONSTRANGERI]:
            constr_pair = constraints_parser(constr)
            if isinstance(constr_pair[1], str):
                constrains[constr_pair[1]] = constr_pair[0]
            else:
                l = constr_pair[1][0]
                r = constr_pair[1][1]
                while l < r:
                    constrains[(l, l+2)] = constr_pair[0]
                    l += 2
        Data.get_teachers()[teacher][CONSTRANGERI] = constrains

    if algorithm == "astar":
        astar(input_path, output_path)
    elif algorithm == "hc":
        hill_climbing(input_path, output_path)
    else:
        print("Invalid algorithm")
        return
    


# Funcție care implementează algoritmul A*
def astar(input_path, output_path):   
    initial_state = State()

    # Ordonam materiile in functie de numarul de profesori care le pot predaau
    subjects = {subject: 0 for subject in Data.get_subjects()}
    for teacher in Data.get_teachers():
        for subject in Data.get_teachers()[teacher][MATERII]:
            subjects[subject] += 1
    subjects = {k: v for k, v in sorted(subjects.items(), key=lambda item: item[1])}

    num_of_states_generated = 0

    for subject in subjects:
        frontier = []
        heappush(frontier, (initial_state.get_cost_g() + initial_state.compute_heuristic(), initial_state))
        discovered = {initial_state: (None, 0)}

        while frontier:
            current_cost, current_state = heappop(frontier)
            current_state.set_cost_g(discovered[current_state][1])
            if current_state.is_final(subject) == True:
                break

            for neigh in current_state.get_next_states(subject):
                num_of_states_generated += 1
                neigh.set_cost_g(current_state.get_cost_g() + -10)
                if (neigh not in discovered) or (neigh.get_cost_g() < discovered[neigh][1]):
                    discovered[neigh] = (current_state, neigh.get_cost_g())
                    heappush(frontier, (current_state.get_cost_g() + neigh.compute_heuristic(), neigh))

        initial_state = current_state.clone()

    state = initial_state

    print('Hard conflicts:', state.get_hard_conflicts(),'\n')
    print('Soft conflicts:', state.get_soft_conflicts(),'\n')
    print('Number of states generated:', num_of_states_generated, '\n')
    write_output(output_path, utils.pretty_print_timetable(state.get_timetable(), input_path))
    

# Functie care implementeaza un hill-climbing semi-stochastic
# (alegem starile cele mai bune, iar daca sunt mai multe alegem random din ele)
def hill_climbing(input_path, output_path):

    # Ordonam materiile in functie de numarul de profesori care le pot predaau
    subjects = {subject: 0 for subject in Data.get_subjects()}
    for teacher in Data.get_teachers():
        for subject in Data.get_teachers()[teacher][MATERII]:
            subjects[subject] += 1
    subjects = {k: v for k, v in sorted(subjects.items(), key=lambda item: item[1])}

    num_of_states_generated = 0

    state = State()
    print ('Seed:', state.get_seed(),'\n')
    random.seed(state.get_seed())

    for subject in subjects:
        while state.is_final(subject) == False:
            next_states = state.get_next_states(subject)
            num_of_states_generated += len(next_states)
            if len(next_states) == 0:
                break

            min_h = min(state.compute_heuristic() for state in next_states)
            next_states = list(filter(lambda x: x.compute_heuristic() == min_h, next_states))

            state = random.choice(next_states)
    
    print('Hard conflicts:', state.get_hard_conflicts(),'\n')
    print('Soft conflicts:', state.get_soft_conflicts(),'\n')
    print('Number of states generated:', num_of_states_generated, '\n')
    write_output(output_path, utils.pretty_print_timetable(state.get_timetable(), input_path))


# Helper functions

def string_to_pair(string):
    return tuple(map(int, string.strip('()').split(', ')))

def interval_to_pair(interval):
    return tuple(map(int, interval.split('-')))

def write_output(output_path, output):
    with open(output_path, "w") as f:
        f.write(output)

def constraints_parser(constraint : str) -> tuple:
    result = ()
    if constraint[0] == '!':
        result += (False,)
        if constraint[1] == '1' or constraint[1] == '8':
            result += (interval_to_pair(constraint[1:]),)
        else:
            result += (constraint[1:],)
    else:
        result += (True,)    
        if constraint[0] == '1' or constraint[0] == '8':
            result += (interval_to_pair(constraint),)
        else:
            result += (constraint,)

    return result

if __name__ == "__main__":
    main()
