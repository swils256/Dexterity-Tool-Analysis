from pandas import set_option
from warnings import filterwarnings
from handDexterity import dexterity_measures

# Turn off warnings
set_option('mode.chained_assignment', None)
filterwarnings("ignore", category=RuntimeWarning)

dexterity_measures.ETL_local(TargetFingers=[1,2,3,4,8,7,6,5], MeanDev_method = 1) 
