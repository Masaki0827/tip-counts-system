import streamlit as st
import db  

import pandas as pd

@st.cache_resource
def initialize_database():
    success = db.create_tables()

    if not success:
        raise RuntimeError("Database initialization failed.")

    return True


try:
    initialize_database()
except RuntimeError:
    st.error(
        "Database initialization failed. "
        "Please check the database connection and application logs."
    )
    st.stop()

st.title("💰Tip Counts System")

# User selects an action from the sidebar
action = st.sidebar.selectbox("Select an action", ["View Tips", "Add Tip", "Update Tip", "Manage Staff"])

if action == "View Tips":
    st.header("This is the tip list")
    tip_totals = db.get_staff_tip_totals()
    if tip_totals:
        df = pd.DataFrame(tip_totals, columns=["Name", "Total Tips (USD)"])
        st.dataframe(
            df,
            column_config={
                "Total Tips (USD)": st.column_config.NumberColumn(
                    format="$%.2f"
                )
            },
        )
    else:
        st.write("No tips found.")  

elif action == "Add Tip":
    st.header("Add a tip! Great job! You are a good person!")
    current_staff = db.get_all_staff()

    if not current_staff:
        st.info(
            "No staff members are registered. "
            "Please add a staff member first."
        )
    else:
        name = st.selectbox(
            "Choose the staff member's name:",
            current_staff,
        )
        amount = st.number_input(
            "Enter the tip amount (USD):",
            min_value=0.0,
            step=0.01,
            format="%.2f",
        )

        if st.button("Add Tip"):
            if amount > 0:
                success = db.add_tip_by_name(name, amount)
                if success:
                    st.success("Tip added successfully!")
                else:
                    st.error("Failed to add tip.")

elif action == "Update Tip":
    st.header("Update the latest tip")
    current_staff = db.get_all_staff()

    if not current_staff:
        st.info(
            "No staff members are registered. "
            "Please add a staff member first."
        )
    else:
        name = st.selectbox(
            "Choose the staff member's name:",
            current_staff,
        )
        new_amount = st.number_input(
            "Enter the new tip amount (USD):",
            min_value=0.0,
            step=0.01,
            format="%.2f",
        )

        if st.button("Update Tip"):
            if new_amount > 0:
                success = db.update_tip_amount(name, new_amount)
                if success:
                    st.success("Tip updated successfully!")
                else:
                    st.error("Failed to update tip.")

elif action == "Manage Staff":
    st.header("Manage Staff Members")

    # Display the result of an operation after st.rerun() refreshes the list.
    if "staff_success_message" in st.session_state:
        st.success(st.session_state.pop("staff_success_message"))

    current_staff = db.get_all_staff()

    st.subheader("Add a New Staff Member")
    new_name_input = st.text_input("Enter a new staff member's name:")
    if st.button("Add Staff"):
        new_name = new_name_input.strip()
        if new_name:
            result = db.add_staff(new_name)
            if result["success"]:
                st.session_state["staff_success_message"] = (
                    f"Staff member '{new_name}' added successfully!"
                )
                st.rerun()
            elif result["error"] == "duplicate_name":
                st.error(
                    f"A staff member named '{new_name}' already exists."
                )
            elif result["error"] == "connection_failed":
                st.error(
                    "Could not connect to the database. "
                    "Please try again later."
                )
            else:
                st.error(
                    "A database error occurred while adding the staff member."
                )
        else:
            st.error("Staff name cannot be empty.")

    st.subheader("Delete a Staff Member")
    name_to_delete = st.selectbox(
        "Choose a staff member to delete:",
        current_staff,
        index=None,
        placeholder="Choose a staff member",
    )

    if name_to_delete:
        tip_summary = db.get_staff_tip_summary(name_to_delete)

        if tip_summary is None:
            st.error("Failed to retrieve the tip information for this staff member.")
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
                "Delete Staff",
                type="primary",
                disabled=confirmation_name != name_to_delete,
            ):
                success = db.delete_staff(name_to_delete)
                if success:
                    st.session_state["staff_success_message"] = (
                        f"Staff member '{name_to_delete}' deleted successfully!"
                    )
                    st.rerun()
                else:
                    st.error(f"Failed to delete staff member '{name_to_delete}'.")
