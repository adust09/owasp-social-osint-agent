FROM python:3.11

# Set the working directory in the container
WORKDIR /app

# Create necessary directories for data, logs, and outputs within the image.
RUN mkdir -p /app/data /app/logs

# Copy the requirements file into the container
# This is done first to leverage Docker's layer caching.
COPY requirements.txt .

# Install any needed packages specified in requirements.txt
# --no-cache-dir reduces image size
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application's code into the container
COPY ./socialosintagent ./socialosintagent

# Use ENTRYPOINT so that docker-compose run arguments (e.g. --stdin)
# are appended to this command instead of replacing it.
ENTRYPOINT ["python", "-m", "socialosintagent.main"]