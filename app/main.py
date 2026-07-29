import streamlit as st
import db  

import pandas as pd

@st.cache_resource
def initialize_database():
    db.create_tables()


initialize_database()

st.title("💰Tip Counts System")

# User selects an action from the sidebar
action = st.sidebar.selectbox("Select an action", ["View Tips", "Add Tip", "Update Tip", "Manage Stuff"])

if action == "View Tips":
    st.header("This is the tip list")
    tip_totals = db.get_stuff_tip_totals()
    if tip_totals:
        df = pd.DataFrame(tip_totals, columns=["Name", "Total Tips"])
        st.dataframe(df)
    else:
        st.write("No tips found.")  

elif action == "Add Tip":
    st.header("Add a tip! Greag job! You are a good person!")
    current_stuff = db.get_all_stuff()  # Fetch the list of all stuff members

    name = st.selectbox("Choose the stuff member's name:", current_stuff)
    amount = st.number_input("Enter the tip amount (in $):", min_value=0, step=1)
    
    if st.button("Add Tip"):
        if amount > 0:
            success = db.add_tip_by_name(name, amount)
            if success:
                st.success("Tip added successfully!")
            else:
                st.error("Failed to add tip.")

elif action == "Update Tip":
    st.header("Update the latest tip")
    current_stuff = db.get_all_stuff()  # Fetch the list of all stuff members

    name = st.selectbox("Choose the stuff member's name:", current_stuff)
    new_amount = st.number_input("Enter the new tip amount (in $):", min_value=0, step=1)
    
    if st.button("Update Tip"):
        if new_amount > 0:
            success = db.update_tip_amount(name, new_amount)
            if success:
                st.success("Tip updated successfully!")
            else:
                st.error("Failed to update tip.")

elif action == "Manage Stuff":
    st.header("Manage Stuff Members")

    # Display the result of an operation after st.rerun() refreshes the list.
    if "stuff_success_message" in st.session_state:
        st.success(st.session_state.pop("stuff_success_message"))

    current_stuff = db.get_all_stuff()  # Fetch the list of all stuff members

    st.subheader("Add a New Stuff Member")
    new_name = st.text_input("Enter a new stuff member's name:")
    if st.button("Add Stuff"):
        if new_name:
            success = db.add_stuff(new_name)
            if success:
                st.session_state["stuff_success_message"] = (
                    f"Stuff member '{new_name}' added successfully!"
                )
                st.rerun()
            else:
                st.error(f"Failed to add stuff member '{new_name}'.")

    st.subheader("Delete a Stuff Member")
    name_to_delete = st.selectbox(
        "Choose a stuff member to delete:",
        current_stuff,
        index=None,
        placeholder="Choose a stuff member",
    )

    if name_to_delete:
        tip_summary = db.get_stuff_tip_summary(name_to_delete)

        if tip_summary is None:
            st.error("Failed to retrieve the tip information for this stuff member.")
        else:
            tip_count, total_amount = tip_summary

            st.warning(
                f"'{name_to_delete}' will be deleted. "
                "This action cannot be undone."
            )
            st.write(
                f"{tip_count} tip record(s) (${total_amount:,.2f}) "
                "will also be deleted."
            )

            confirmation_name = st.text_input(
                f"Type '{name_to_delete}' to confirm:",
                key=f"delete_confirmation_{name_to_delete}",
            )

            if st.button(
                "Delete Stuff",
                type="primary",
                disabled=confirmation_name != name_to_delete,
            ):
                success = db.delete_stuff(name_to_delete)
                if success:
                    st.session_state["stuff_success_message"] = (
                        f"Stuff member '{name_to_delete}' deleted successfully!"
                    )
                    st.rerun()
                else:
                    st.error(f"Failed to delete stuff member '{name_to_delete}'.")
