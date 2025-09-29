from application_agent.ui.ui_main import MY_WEB_APP

def main():
    print("Hello from application agent!")
    my_app = MY_WEB_APP()
    my_app()

    # my_agent = JobSearchAgent()
    # # response = my_agent("search for jobs as a data scientist in Stuttgart.")
    # response = my_agent("search for two jobs as a data scientist in Stuttgart.")

    # print(response)
    


if __name__ == "__main__":
    main()