import pandas as pd
import numpy as np
import os
import math
from glob import glob
import time
import warnings

# Basic configuration:


# This may be the most important configuration in this function:
# Please choose how you want to calculate mean deviation by choosing
# 1. Which finger(s) are you interested in?
""" 0: left pinky, 1: left ring ... 9: right pinky"""
#TargetFingers = [2,3,6,7]
# 2. Which fingers are considered enslaved?
""" 0: Other fingers at the same hand are considered enslaved. """
""" 1: Only the index, middle, ring, and pinky of the same hand will be considered in enslavement. """
# Choose 0 or 1 here (simply comment out the option you don't want by adding a '#' in front of it):
#MeanDev_method = 1
#MeanDev_method = 0


# Toggle for the calculation of log indices in the output
""" 0: Final log indices will be the average of all valid log indices in measurements"""
""" 1: Final log indices will be the log of average slope (so that the final log indices will align with the final slope)"""
#log_index_toggle = 1
log_index_toggle = 0


# This variable controls the number of measurements we consider when calculating the baseline forces.
# According to Ken, 3-5 may be an ideal batch size. This number should be reviewed.
IND_Base_Size = 1


# Define constants here
# Configue: trail duration, MVF threshold, MVF percentile, baseline size

# The valid duration for the MVF and IND phase
# Subtract 10ms as hedge to weirdness in Windows timing
MVF_dur = 2000 - 10
IND_dur = 500 - 10
# Need to pass this threshold to start measuring
MVF_threshold = 250
# Use to conditionally average or select the two MVF measurements per finger
MVF_proptest = 0.60
# Percentile for calculating MVF
PTile_val = 0.80

# -----------------------------------------------------------------------------------

# The application wrote strings with a leading space. this step is to remove it
def trimming(df):
    df_obj = df.select_dtypes(['object'])
    df[df_obj.columns] = df_obj.apply(lambda x: x.str.lstrip())


def transform_MVF(justMVF_orig):
    """
    This function processes the MVF stage data and generates MVF table.
    """
    # Turn off the SettingWithCopyWarning
    pd.set_option('mode.chained_assignment', None)

    # Generated new factor PASS as a mask, which codes the first and second trials for each finger. (0 means first pass and 1 means second pass)
    justMVF_orig.loc[:,'PASS'] = np.where(justMVF_orig.tnum <= 10, 1,2)

    ''' Extracting the relevant samples for MVF trials using holdduration. The first step is just to extract
    trials where the holdduration is greater than the MVF_dur. For now, as long
    as the holdduration exceeds MVF_dur the trials are valid. '''

    # justMVF_filt1 contains MVF trials that are valid
    justMVF_orig = justMVF_orig.query("holdduration > @MVF_dur")
    justMVF_orig_group = justMVF_orig.groupby(['SubjType', 'SubNum', 'SessID', 'tnum'],sort=False)
    justMVF_orig['maxts'] = justMVF_orig_group['TimeStamp'].transform('max')
    justMVF_orig['holddur'] = justMVF_orig_group['holdduration'].transform('mean')
    justMVF_orig['theres'] = justMVF_orig['maxts'] - justMVF_orig['holdduration']
    justMVF_filt1 = justMVF_orig.query("TimeStamp > theres")

    # AREA just means we're accessing the primary data of force.
    # Elect relevant variables.
    justMVF_AREA = justMVF_filt1[['SubjType', 'SubNum', 'SessID', 'PASS', 'tnum', 'TimeStamp', 'index', 'target', 'hand', 'F1', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7', 'F8', 'F9', 'F10']]

    # Convert to long format
    justMVF_AREA_long = pd.melt(justMVF_AREA, var_name='Finger', value_name='Force', value_vars=['F1', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7', 'F8', 'F9', 'F10'], id_vars=['SubjType', 'SubNum', 'SessID', 'PASS', 'tnum', 'TimeStamp', 'index', 'target', 'hand'])

    # Generate new factor, FH, to code for hand.
    # FH: factor for fingers within hand - left or right
    justMVF_AREA_long['FH'] = justMVF_AREA_long['Finger'].apply(lambda x: 'Left' if x in ['F1', 'F2', 'F3', 'F3', 'F5'] else 'right')

    # Remove all enslavement data in justMVF_AREA_long
    justMVF_AREA_long = justMVF_AREA_long[((justMVF_AREA_long.target == 0) & (justMVF_AREA_long.Finger == "F1")) |
                                        ((justMVF_AREA_long.target == 1) & (justMVF_AREA_long.Finger == "F2")) |
                                        ((justMVF_AREA_long.target == 2) & (justMVF_AREA_long.Finger == "F3")) |
                                        ((justMVF_AREA_long.target == 3) & (justMVF_AREA_long.Finger == "F4")) |
                                        ((justMVF_AREA_long.target == 4) & (justMVF_AREA_long.Finger == "F5")) |
                                        ((justMVF_AREA_long.target == 5) & (justMVF_AREA_long.Finger == "F6")) |
                                        ((justMVF_AREA_long.target == 6) & (justMVF_AREA_long.Finger == "F7")) |
                                        ((justMVF_AREA_long.target == 7) & (justMVF_AREA_long.Finger == "F8")) |
                                        ((justMVF_AREA_long.target == 8) & (justMVF_AREA_long.Finger == "F9")) |
                                        ((justMVF_AREA_long.target == 9) & (justMVF_AREA_long.Finger == "F10"))]

    # Calculate the quantile used for calculating the target force in stage 2
    justMVF_AREA_long['MVFPT'] = justMVF_AREA_long.groupby(['SubjType', 'SubNum', 'SessID', 'PASS', 'Finger'], sort=False)['Force'].transform(lambda x: x.quantile(PTile_val))

    # Construct Target Finger MVF Base Table
    MVF_table = (justMVF_AREA_long
    .groupby(['SubjType', 'SubNum', 'SessID', 'PASS', 'Finger'],sort=False, as_index=False)
    .agg({'MVFPT': 'mean'}))
    MVF_table['unite'] = MVF_table['PASS'].astype(str) + '_' + MVF_table['Finger']
    MVF_table = pd.pivot_table(MVF_table, columns='unite', values='MVFPT', index=['SubjType', 'SubNum', 'SessID'])
    MVF_table.reset_index(inplace=True)
    MVF_table.columns.name = None
    MVF_table.columns = ['SubjType', 'SubNum', 'SessID', 'P1F1', 'P1F2', 'P1F3', 'P1F4', 'P1F5', 'P1F6',
                            'P1F7', 'P1F8', 'P1F9', 'P1F10', 'P2F1', 'P2F2', 'P2F3', 'P2F4', 'P2F5', 'P2F6',
                            'P2F7', 'P2F8', 'P2F9', 'P2F10']
    
    # There should not be zero peak force.
    MVF_table = MVF_table.loc[(MVF_table[['P1F1', 'P1F2', 'P1F3', 'P1F4', 'P1F5', 'P1F6',
                                'P1F7', 'P1F8', 'P1F9', 'P1F10', 'P2F1', 'P2F2', 'P2F3', 'P2F4', 'P2F5', 'P2F6',
                                'P2F7', 'P2F8', 'P2F9', 'P2F10']] != 0).all(axis=1)]

    # Compute the MVF baseline used in stage 2
    res_list = []
    for i in range(1,11):
        res_list.append("MVFPTF" + str(i))

    for new_column in res_list:
        MVF_table[new_column] = np.nan

    def compute_baseline(row):
        for i in range(1,11):
            p1 = row["P1F" + str(i)]
            p2 = row["P2F" + str(i)]
            prop = p1 / p2
            if p1 > p2:
                prop = p2 / p1
            if prop > MVF_proptest:
                row["MVFPTF" + str(i)] = (p1 + p2) / 2
            else:
                row["MVFPTF" + str(i)] = max(p1,p2)
        return row

    MVF_table = MVF_table.apply(compute_baseline, axis=1)
    
    return MVF_table


def transform_IND(justIND_orig, TargetFingers, MeanDev_method):
    """
    This function processes the IND stage data and generates IND table.
    """

    # Only keep trials where the hold duration is greater than IND_dur
    justIND_orig = justIND_orig.query("holdduration > @IND_dur")
    # Extract key variables
    justIND_AREA = justIND_orig[['SubjType', 'SubNum', 'SessID', 'forcelevel','level', 'tnum', 'TimeStamp', 'index', 
                                    'target', 'hand', 'F1', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7', 'F8', 'F9', 'F10']]

    justIND_AREA['hand'] = justIND_AREA['target'].apply(lambda x: 'LEFT' if x in [0,1,2,3,4] else 'RIGHT')

    # Use the first @IND_Base_Size observation as baseline to calculate mean deviation
    # Configue: way to calculate baseline force for mean deviation
    for i in range(1,11):
        col_name = "F" + str(i)
        justIND_AREA[col_name+"bf"] = justIND_AREA.groupby(['SubjType', 'SubNum', 'SessID', 'forcelevel', 'tnum'], sort=False)[col_name].transform(lambda x: np.average(x[0:IND_Base_Size]))

    # Calculate the Mean Deviation for each individual trial
    # Sum the squared deviations for each sample, then take average from all observations
    # Currently this script can calculate the mean deviation in one of the two ways. However, this has to be reviewed.
    # There are two functions to calculate the mean deviation here. calc_MD0 considers enslaved fingers as the other nine fingers.
    # calc_MD0_thumb only considers fingers of the same hand. 
    # calc_MD0_no_thumb only considers index, middle, ring, and pinky of the same hand.
    def calc_MD0(row):
        dev = []
        for i in range(1,11):
            col_name = "F" + str(i)
            dev.append(pow(row[col_name]-row[col_name+"bf"],2))
        dev[row['target']] = 0
        return math.sqrt(sum(dev))

    def calc_MD0_thumb(row):
        dev = []
        tar = row['target']
        if row['hand'] == "LEFT":
            for i in range(1,6):
                col_name = "F" + str(i)
                dev.append(pow(row[col_name]-row[col_name+"bf"],2))
            dev[tar] = 0
        else:
            for i in range(6,11):
                col_name = "F" + str(i)
                dev.append(pow(row[col_name]-row[col_name+"bf"],2))
            dev[tar-5] = 0
        return math.sqrt(sum(dev))

    def calc_MD0_no_thumb(row):
        dev = []
        tar = row['target']
        if row['hand'] == "LEFT":
            for i in range(1,5):
                col_name = "F" + str(i)
                dev.append(pow(row[col_name]-row[col_name+"bf"],2))
            if tar != 4:
                dev[tar] = 0
        else:
            for i in range(7,11):
                col_name = "F" + str(i)
                dev.append(pow(row[col_name]-row[col_name+"bf"],2))
            if tar != 5:
                dev[tar-6] = 0
        return math.sqrt(sum(dev))

    # Filter out fingers that we are not insterested in:
    justIND_AREA = justIND_AREA[justIND_AREA['target'].isin(TargetFingers)]

    # Apply function to calculate mean deviation according to MeanDev_method
    if MeanDev_method:
        justIND_AREA['MD0'] = justIND_AREA.apply(lambda x: calc_MD0_no_thumb(x), axis=1)
    else:
        justIND_AREA['MD0'] = justIND_AREA.apply(lambda x: calc_MD0_thumb(x), axis=1)

    justIND_AREA = (
        justIND_AREA
        .groupby(['SubjType', 'SubNum', 'SessID', 'forcelevel', 'tnum', 'hand'])
        .apply(lambda x: pd.Series({
            'target': np.mean(x['target']),
            'RT': max(x['TimeStamp']),
            'MeanDev': np.mean(x['MD0']),
            'TRIALforce': np.mean(x['level'])
        }))
        .reset_index()
    )
    justIND_AREA['PropDev'] = justIND_AREA['MeanDev'] / justIND_AREA['TRIALforce']
    justIND_AREA['target'] = justIND_AREA['target'].astype(int)

    # Calculate the average reaction time and average deviation for each force level
    justIND_AREA_AVG = (
        justIND_AREA
        .groupby(['SubjType', 'SubNum', 'SessID', 'forcelevel'])
        .apply(lambda x: pd.Series({
            'AvgRT': np.mean(x['RT']),
            'AvgMeanDev': np.mean(x['MeanDev'])
        }))
        .reset_index()
    )

    # Turn it into wide format so it can be combined with the final table
    justIND_AREA_AVG_RT = (
        justIND_AREA_AVG
        .pivot_table(columns='forcelevel', values='AvgRT',index=['SubjType', 'SubNum', 'SessID'])
        .rename_axis(None, axis=1)
        .reset_index()
    )
    justIND_AREA_AVG_RT.rename(columns={0: 'RTF1', 1: 'RTF2'}, inplace=True)

    # Calculate slopes
    # GMeanDev is a raw measure of enslavement
    # justIND_AREA_slope overlaps with a previous calculation on justIND_AREA_AVG, but we need to use it to calculate slopes
    justIND_AREA_slope = (
        justIND_AREA
        .groupby(['SubjType', 'SubNum', 'SessID', 'forcelevel', 'hand', 'target'])
        .apply(lambda x: pd.Series({
            'meanRT': np.mean(x['RT']),
            'GMeanDev': np.mean(x['MeanDev']),
            'TRIALforce': np.mean(x['TRIALforce'])
        }))
        .reset_index()
    )

    justIND_AREA_slope_wide1 = (
        justIND_AREA_slope[['SubjType', 'SubNum', 'SessID', 'target', 'forcelevel', 'GMeanDev']]
        .pivot_table(columns='forcelevel', values='GMeanDev',index=['SubjType', 'SubNum', 'SessID', 'target'])
        .rename_axis(None, axis=1)
        .reset_index()
    )

    justIND_AREA_slope_wide2 = (
        justIND_AREA_slope[['SubjType', 'SubNum', 'SessID', 'target', 'forcelevel', 'TRIALforce']]
        .pivot_table(columns='forcelevel', values='TRIALforce',index=['SubjType', 'SubNum', 'SessID', 'target'])
        .rename_axis(None, axis=1)
        .reset_index()
    )

    justIND_AREA_slope_wide = (
        justIND_AREA_slope_wide1
        .merge(justIND_AREA_slope_wide2, on=['SubjType', 'SubNum', 'SessID', 'target'])
    )

    # Y1 and Y2 are the mean deviations for forcelevel 1 and 2
    # X1 and X2 are the target force (80 or whatever percentile) of force levels 1 and 2, respectively
    justIND_AREA_slope_wide.columns = ['SubjType', 'SubNum', 'SessID', 'target', 'Y1', 'Y2', 'X1', 'X2']

    # Higher Index value indicates greater individuation or lower enslavement - flat slope.

    # For the impaired, as target force increases so does enslavement. So we have a positive
    # slope for point force level 1 to point force level 2. A flat line would indicate that
    # enslavement is not correlated with the increase in force.  In the orginal paper they
    # calulated a linear regression then extracted the slope for this value.   The log
    # transformation insures that the index doesn't drop below 0 (I think).  An index of
    # zero means essentially no indviduation.  

    # steep slope (lots of enslavement) -> Lower index value
    # shallow slope (little to no enslavement) -> Higher index value

    # Some slopes may be negative. NaN will be removed in the next step. Turn off the warning here:
    warnings.filterwarnings("ignore", category=RuntimeWarning)

    justIND_AREA_slope_wide['Slope'] = (justIND_AREA_slope_wide['Y2'] - justIND_AREA_slope_wide['Y1']) / (justIND_AREA_slope_wide['X2'] - justIND_AREA_slope_wide['X1'])
    justIND_AREA_slope_wide['Idx_nlog'] = -np.log(justIND_AREA_slope_wide['Slope'])
    justIND_AREA_slope_wide['Idx_nlog10'] = -np.log10(justIND_AREA_slope_wide['Slope'])

    # When summarizing the Idx_nlog and Idx_nlog10, NaNs are ignored. NaNs appear when the slope is smaller than 0. Whether and how we should fill the NaNs should be reviewed.
    justIND_AREA_slope_wide_sum = (
        justIND_AREA_slope_wide
        .groupby(['SubjType', 'SubNum', 'SessID'])
        .apply(lambda x: pd.Series({
            'Slope': np.mean(x['Slope']),
            'Idx_nlog': np.nanmean(x['Idx_nlog']),
            'Idx_nlog10': np.nanmean(x['Idx_nlog10']),
            'DevF1': np.mean(x['Y1']),
            'DevF2': np.mean(x['Y2']),
            'TarF1': np.mean(x['X1']),
            'TarF2': np.mean(x['X2']),
            'Pos_Slope': sum(x['Slope'] > 0)
        }))
        .reset_index()
    )

    # If the toggle is on, log indices will be calculated based on the average slope of each test. But this may produce lots of NaNs.
    if log_index_toggle:
        justIND_AREA_slope_wide_sum['Idx_nlog'] = -np.log(justIND_AREA_slope_wide_sum['Slope'])
        justIND_AREA_slope_wide_sum['Idx_nlog10'] = -np.log10(justIND_AREA_slope_wide_sum['Slope'])

    # Create the final IND_table
    IND_table = justIND_AREA_slope_wide_sum.merge(justIND_AREA_AVG_RT, on=['SubjType', 'SubNum', 'SessID'])

    # Calculate PropDev
    IND_table['PropDevF1'] = IND_table['DevF1'] / IND_table['TarF1']
    IND_table['PropDevF2'] = IND_table['DevF2'] / IND_table['TarF2']

    # Reorder columns for better visibility
    IND_table = IND_table[['SubjType', 'SubNum', 'SessID', 'TarF1', 'TarF2', 'DevF1', 'DevF2', 'PropDevF1', 'PropDevF2', 'RTF1', 'RTF2', 'Slope', 'Pos_Slope','Idx_nlog', 'Idx_nlog10']]

    return IND_table


def transform(df, TargetFingers, MeanDev_method):
    """
    This function takes a data frame as input and output dexterity matrics.
    """

    df.columns = ['tnum','index','SubNum','SessID','SubjType','Sex','DomHand',
    'Year','Month','Day','Hour','Minute','Run','trialtype_int','trialtype',
    'target','forcelevel','hand','TimeStamp','ToggleVal','ToggleVal_Check',
    'NormSpoiled','MVF_Score','level','lower','upper','holdduration',
    'thevars.totduration','AREA_FORCE','F1','F2','F3','F4','F5','F6',
    'F7','F8','F9','F10','AREA','AF1','AF2','AF3','AF4','AF5','AF6',
    'AF7','AF8','AF9','AF10','PEAK_FORCE','PFF1','PFF2','PFF3','PFF4',
    'PFF5','PFF6','PFF7','PFF8','PFF9','PFF10']

    trimming(df)

    # separate the MVF and IND sessions from the master dataframe
    justMVF_orig = df.query("trialtype == 'MVF'")
    justIND_orig = df.query("trialtype == 'IND'")

    MVF_table = transform_MVF(justMVF_orig)
    IND_table = transform_IND(justIND_orig, TargetFingers, MeanDev_method)
    
    # Create a master table that combines data from IND_table and MVF_table
    MASTER_table = IND_table.merge(MVF_table, on=['SubjType', 'SubNum', 'SessID'])

    return MASTER_table


def ETL_GCS(file_name: str, in_bucket: str, out_bucket: str, ti) -> None:
    """
    This function extracts raw data file "file_name" from "in_bucket" in 
    google cloud storage, generate dexterity matrics, and load to "out_bucket".
    """
    # Extract input file from google cloud storage
    from google.cloud import storage
    PROJECT = 'hand-dexterity-project'
    client = storage.Client()
    bucket = client.bucket(in_bucket, PROJECT)
    blob = bucket.get_blob(file_name)
    bt = blob.download_as_string()
    from io import StringIO
    s = str(bt, "utf-8")
    s = StringIO(s)

    # Create dataframe using the raw data file
    df = pd.read_csv(s)

    # Generate dexterity matrics
    MASTER_table = transform(df, [2,3,6,7], 1)

    # Load the dexterity matrics to destination bucket
    test_id = file_name.replace("HF_", "").replace("_raw.txt", "")

    bucket = client.bucket(out_bucket,PROJECT)
    blob = bucket.blob("HF_"+test_id+"_report.csv")

    blob.upload_from_string(MASTER_table.to_csv(index=False))

    ti.xcom_push(key='test_id',value=test_id)

def ETL_local(TargetFingers, MeanDev_method):
    # Extract input files from data folder
    try:
        os.chdir("./data")
    except FileNotFoundError:
        print("Remember to update current directory")
    df = pd.concat([pd.read_csv(file, header = None) for file in glob('*.txt')])
    os.chdir("../")

    # Generate dexterity matrics
    MASTER_table = transform(df, TargetFingers, MeanDev_method)

    # Load the dexterity matrics to output folder
    timestr = time.strftime("%Y%m%d_%H%M")
    i = 1
    while os.path.isfile("./out/"+"dexterity_measures_"+timestr+"_"+str(i)+".csv"):
        i+=1
    path = "./out/"+"dexterity_measures_"+timestr+"_"+str(i)+".csv"
    MASTER_table.to_csv(path, index=False)
