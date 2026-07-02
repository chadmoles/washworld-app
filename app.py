import streamlit as st
import pandas as pd
from datetime import datetime
import json
import os

# Set page configuration for mobile layout
st.set_page_config(page_title="Washworld Tracker", page_icon="🌊", layout="centered")

DATA_FILE = "washworld_web_data.json"

# --- SYSTEM REFERENCE MANUAL DATA (Section 7) ---
CIRCUIT_BREAKERS = {
    "301CB": "1A - PLC Power Feed", "302CB": "1A - Modem Outlet Panel",
    "303CB": "1A - 24 VDC System Power Supply", "304CB": "6A - Emergency Stop Motor Circuits",
    "305CB": "6A - Low Pressure Solenoids Outputs 4/0 - 4/7", "306CB": "6A - Low Pressure Solenoids Outputs 4/8 - 4/15",
    "307CB": "10A - 24 VAC System Rail/Gantry Heat", "102CB": "6A 2P - 24 VAC Cabinet Transformer Primary",
    "103CB": "16A 3P - Speed Controller / VFD Mains Input", "201CB": "6A 3P - Chemical/Solution Delivery Pump",
    "202CB": "13A 2P - Spot Free RO Delivery Pump", "203CB": "13A 2P - Anti-Freeze Rail Heat Element",
    "204CB": "10A 1P - Instructional Sign / In-Bay Visual Lights"
}

IO_MAPS = {
    "Inputs": {
        "I:1/0": "Wire 800 - Underbody Sensor Beam Receiver", "I:1/1": "Wire 801 - Front Loading Photo-Eye Receiver",
        "I:1/2": "Wire 802 - Vehicle Width Measurement Sensor Eye", "I:1/3": "Wire 803 - Gantry/Trolley Right Limit Prox Switch",
        "I:1/4": "Wire 804 - Gantry/Trolley Left Limit Prox Switch", "I:1/5": "Wire 805 - Carriage Front Limit Home Prox Switch",
        "I:1/6": "Wire 806 - Carriage Middle Tracking Limit Prox Switch", "I:1/7": "Wire 807 - Carriage Rear Safety Limit Prox Switch",
        "I:1/8": "Wire 808 - Width Measurement Pulse Counter Switch", "I:1/9": "Wire 809 - Floor Treadle Vehicle Stop Switch Pad",
        "I:1/10": "Wire 810 - Spray Arch Impact Switch & T-Bar Reed Safety", "I:1/11": "Wire 811 - Global Emergency Stop (E-Stop) String Input",
        "I:1/12": "Wire 812 - Manual Control Joystick Key Enable Switch", "I:1/13": "Wire 813 - Low Water Float Switch - Main Supply Tank",
        "I:1/14": "Wire 814 - Low Water Float Switch - RO Basin Tank", "I:1/15": "Wire 106 - Speed Controller (VFD) Fault Output Interlock",
        "I:0/5": "Wire 605 - Spray Arch Index Status - Position Switch ON", "I:0/6": "Wire 606 - Spray Arch Index Status - Position Switch ON",
        "I:0/7": "Wire 607 - Spray Arch Index Status - Position Switch OFF", "I:0/8": "Wire 608 - Main Tank Fresh Water Float Valve Input",
        "I:0/11": "Wire 611 - Rear Loading Vehicle Position Photo-Eye Receiver"
    },
    "Outputs": {
        "O:4/0": "Wire 1100 - Foaming Polish Chemical Delivery Solenoid Valve", "O:4/4": "Wire 1104 - Spray Arch High-Pressure to Underbody Changeover",
        "O:4/5": "Wire 1105 - High-Pressure Resource Conservation Valve", "O:4/7": "Wire 1107 - Low Pressure Soap/Presoak Delivery Valve #1",
        "O:4/15": "Wire 1115 - Roof-Mounted/Stand-Alone Dryer Blowers Relay", "O:0/3": "Wire 703 - Main Supply Tank Fresh Water Fill Solenoid Valve",
        "O:0/6": "Wire 706 - Carriage Travel Drive Motor Engaged Output", "O:0/7": "Wire 707 - Trolley Cross-Travel Drive Motor Engaged Output",
        "O:0/8": "Wire 708 - Spray Arch Rotational Drive Motor Index Command", "O:0/9": "Wire 709 - High Pressure Water Delivery Pump Starter Contactor"
    }
}

PLC_CODES = {
    "Code 01 - Entrance Time-out": "Entrance timer too short; faulty floor pad switch. Remedy: Adjust delay timer software or check pad wiring.",
    "Code 02 - Speed Controller Overload": "VFD fault or breaker tripped. Drops out Input I:1/15 loop. Remedy: Reset breaker 103CB, check motor lines.",
    "Code 03 - Front & Rear Limit ON Simultaneously": "Front (I:1/5) and Rear (I:1/7) active together. Remedy: Adjust flags or inflate tires to 25-30 PSI.",
    "Code 07 - Arch Rotate Failure": "Arch failed to complete shift in 3 seconds. Remedy: Check 2mm prox gap, check oil, check output O:0/8.",
    "Code 10 - Impact Switch Hit / Structural Abort": "Input I:1/10 locked ON. Arch hit vehicle. Remedy: Switch to manual, replace broken shear bolt.",
    "Code 24 - Low Water Main Tank": "Low water switch (I:1/13) active. HP Pump cut off. Remedy: Open water supply valves, inspect float switch.",
    "Code 28 - Max Tank Fill Time Exceeded": "Main tank fill solenoid active 5 mins without input I:0/8. Remedy: Check 24VDC at PLC input 0/8.",
    "Code 39 - Wash Out of Service (15 Mins Continuous)": "System stuck in uncorrected fault state over 15 mins. Remedy: Clear parent error, toggle joystick.",
    "Code 60 - Prox 0/5 Turned ON Incorrectly": "Arch switch 0/5 triggered out of sequence (Wire 605). Remedy: Adjust head gap to 2mm from metal cam."
}

# --- DATABASE ENGINE ---
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {
        "faults": [],
        "pm_tasks": [
            {"id": 1, "task": "Check drive tire air pressures (Maintain 25-30 PSI)", "interval": "Weekly", "last_done": "Never"},
            {"id": 2, "task": "Check HP Pump belt tension (0.02\" deflection limit)", "interval": "Monthly", "last_done": "Never"},
            {"id": 3, "task": "Grease carriage track and cross-travel roller bearings", "interval": "Monthly", "last_done": "Never"},
            {"id": 4, "task": "Clean and align all photo-eye lenses in bay", "interval": "Weekly", "last_done": "Never"},
            {"id": 5, "task": "Inspect spray arch index prox clearances (2mm gap)", "interval": "Quarterly", "last_done": "Never"}
        ],
        "pm_history": []
    }

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

data = load_data()

# --- APP INTERFACE UI ---
st.title("🌊 Washworld High Velocity")
st.subheader("Ultimate Command & Maintenance Dashboard")

menu = st.sidebar.radio("Navigation Menu", ["Live Fault Dashboard", "Preventative Maintenance (PM)", "Section 7 Blueprint Lookup"])

# --- MENU 1: FAULT DASHBOARD ---
if menu == "Live Fault Dashboard":
    st.header("🚨 Live Bay Incident Tracker")
    
    with st.form("Log Fault Form", clear_on_submit=True):
        st.write("**Record Live Breakdown or Error Code:**")
        fault_type = st.selectbox("Select Display Error Code or Asset Area", ["Custom / Unlisted"] + list(PLC_CODES.keys()))
        
        custom_ref = ""
        if fault_type == "Custom / Unlisted":
            custom_ref = st.text_input("Enter Custom Asset or Code Name (e.g., Code 53, Water Softener)")
            
        tech_name = st.text_input("Attending Technician Name")
        symptom_notes = st.text_area("Observations or Repair Actions Taken")
        
        submit_fault = st.form_submit_button("Log Incident to System")
        
        if submit_fault:
            final_ref = custom_ref if fault_type == "Custom / Unlisted" else fault_type
            if final_ref and tech_name:
                new_incident = {
                    "id": len(data["faults"]) + 1,
                    "stamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "reference": final_ref,
                    "technician": tech_name,
                    "details": symptom_notes,
                    "status": "Open"
                }
                data["faults"].append(new_incident)
                save_data(data)
                st.success("Incident recorded into live bay log memory!")
            else:
                st.error("Please fill out both the Code/Asset area and the Technician name fields.")

    st.markdown("---")
    st.subheader("📋 Active Unresolved Bay Faults")
    open_items = [f for f in data["faults"] if f["status"] == "Open"]
    
    if not open_items:
        st.balloons()
        st.success("Zero active open faults! Washworld High Velocity system is fully operational.")
    else:
        for f in open_items:
            with st.expander(f"⚠️ ID #{f['id']} | {f['reference']} ({f['stamp']})"):
                st.write(f"**Logged By:** {f['technician']}")
                st.write(f"**Symptom Details:** {f['details']}")
                if st.button(f"Mark ID #{f['id']} as Resolved & Clear Bay", key=f"resolve_{f['id']}"):
                    f["status"] = "Resolved"
                    f["clear_stamp"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                    save_data(data)
                    st.rerun()

# --- MENU 2: PREVENTATIVE MAINTENANCE ---
elif menu == "Preventative Maintenance (PM)":
    st.header("🛠️ Preventative Maintenance Terminal")
    
    st.subheader("Active Scheduled Routines")
    for t in data["pm_tasks"]:
        st.info(f"**{t['task']}**\n\n*Schedule:* {t['interval']} | *Last Serviced:* {t['last_done']}")
        
    st.markdown("---")
    st.subheader("Log Executed PM Maintenance Task")
    with st.form("Log PM Form", clear_on_submit=True):
        task_options = {t["id"]: t["task"] for t in data["pm_tasks"]}
        selected_task_id = st.selectbox("Select Scheduled Task Performed", options=list(task_options.keys()), format_func=lambda x: task_options[x])
        pm_tech = st.text_input("Technician Name")
        pm_notes = st.text_area("Service Measurements (e.g., Checked tire pressure, set to 28 PSI)")
        
        submit_pm = st.form_submit_button("Lock PM Record to Database")
        
        if submit_pm:
            if pm_tech:
                stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
                for t in data["pm_tasks"]:
                    if t["id"] == selected_task_id:
                        t["last_done"] = stamp
                        break
                
                new_pm_history = {
                    "task_id": selected_task_id,
                    "task_name": task_options[selected_task_id],
                    "date": stamp,
                    "technician": pm_tech,
                    "observations": pm_notes
                }
                data["pm_history"].append(new_pm_history)
                save_data(data)
                st.success("Maintenance event logged successfully!")
